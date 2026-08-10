package io.reflectoring.buckpal.adapter.out.domain;

import io.reflectoring.buckpal.application.domain.model.Account;
import io.reflectoring.buckpal.application.domain.model.Account.AccountId;
import io.reflectoring.buckpal.application.domain.model.Activity;
import io.reflectoring.buckpal.application.domain.model.ActivityWindow;
import io.reflectoring.buckpal.application.domain.model.Money;
import io.reflectoring.buckpal.application.domain.service.InsufficientFundsException;
import io.reflectoring.buckpal.application.domain.service.ThresholdExceededException;
import io.reflectoring.buckpal.application.port.out.LoadAccountPort;
import io.reflectoring.buckpal.application.port.out.UpdateAccountStatePort;
import io.reflectoring.buckpal.common.DomainServiceAdapter;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.RestTemplate;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Collectors;

/**
 * Outgoing adapter that implements {@link LoadAccountPort} and {@link UpdateAccountStatePort}
 * by delegating raw entity storage to the JPA persistence adapter and domain logic computation
 * to a Python domain service over HTTP.
 *
 * <p>This adapter is only active when {@code domain.service.enabled=true} is set, to avoid
 * conflicting with the JPA persistence adapter in environments where the Python service is
 * not available.
 *
 * <p>Flow for {@code loadAccount}:
 * <ol>
 *   <li>Load raw entity data via the JPA {@link LoadAccountPort} delegate.</li>
 *   <li>POST the account state to {@code /balance} on the Python service.</li>
 *   <li>Reconstruct and return an {@link Account} domain object with the computed balance.</li>
 * </ol>
 *
 * <p>Flow for {@code updateActivities}:
 * <ol>
 *   <li>POST the full account state to {@code /transfer} on the Python service.</li>
 *   <li>Receive new activities from the Python service.</li>
 *   <li>Delegate persistence of the new activities to the JPA {@link UpdateAccountStatePort}.</li>
 * </ol>
 */
@DomainServiceAdapter
@Slf4j
@ConditionalOnProperty(name = "domain.service.enabled", havingValue = "true")
public class HttpDomainAdapter implements LoadAccountPort, UpdateAccountStatePort {

    private final RestTemplate restTemplate;
    private final String domainServiceUrl;
    private final LoadAccountPort jpaLoadAccountPort;
    private final UpdateAccountStatePort jpaUpdateAccountStatePort;

    public HttpDomainAdapter(
            RestTemplate restTemplate,
            @Value("${domain.service.url:http://localhost:8081}") String domainServiceUrl,
            @Qualifier("accountPersistenceAdapter") LoadAccountPort jpaLoadAccountPort,
            @Qualifier("accountPersistenceAdapter") UpdateAccountStatePort jpaUpdateAccountStatePort) {
        this.restTemplate = restTemplate;
        this.domainServiceUrl = domainServiceUrl;
        this.jpaLoadAccountPort = jpaLoadAccountPort;
        this.jpaUpdateAccountStatePort = jpaUpdateAccountStatePort;
    }

    // -------------------------------------------------------------------------
    // LoadAccountPort
    // -------------------------------------------------------------------------

    @Override
    public Account loadAccount(AccountId accountId, LocalDateTime baselineDate) {
        // Step 1: Load raw entity data from JPA persistence adapter
        Account rawAccount = jpaLoadAccountPort.loadAccount(accountId, baselineDate);

        // Step 2: Build request payload for Python service
        BalanceRequest request = buildBalanceRequest(rawAccount);

        // Step 3: Call Python service POST /balance
        BalanceResponse response = postToPythonService("/balance", request, BalanceResponse.class);

        // Step 4: Reconstruct Account with computed balance
        return reconstructAccount(rawAccount, response.balance());
    }

    // -------------------------------------------------------------------------
    // UpdateAccountStatePort
    // -------------------------------------------------------------------------

    @Override
    public void updateActivities(Account account) {
        // Step 1: Build request payload for Python service
        TransferRequest request = buildTransferRequest(account);

        // Step 2: Call Python service POST /transfer
        TransferResponse response = postToPythonService("/transfer", request, TransferResponse.class);

        // Step 3: Reconstruct account with new activities from Python service
        Account accountWithNewActivities = reconstructAccountWithActivities(account, response.activities());

        // Step 4: Delegate persistence to JPA adapter
        jpaUpdateAccountStatePort.updateActivities(accountWithNewActivities);
    }

    // -------------------------------------------------------------------------
    // HTTP communication helpers
    // -------------------------------------------------------------------------

    private <T> T postToPythonService(String path, Object request, Class<T> responseType) {
        String url = domainServiceUrl + path;
        try {
            ResponseEntity<T> responseEntity = restTemplate.postForEntity(url, request, responseType);
            return responseEntity.getBody();
        } catch (HttpClientErrorException e) {
            if (e.getStatusCode() == HttpStatus.CONFLICT) {
                throw new InsufficientFundsException();
            }
            if (e.getStatusCode() == HttpStatus.UNPROCESSABLE_ENTITY) {
                throw new ThresholdExceededException(Money.ZERO, Money.ZERO);
            }
            throw e;
        }
    }

    // -------------------------------------------------------------------------
    // Domain object <-> DTO mapping helpers
    // -------------------------------------------------------------------------

    private BalanceRequest buildBalanceRequest(Account account) {
        Long accountId = account.getId()
                .map(AccountId::getValue)
                .orElse(null);

        List<ActivityDto> activityDtos = account.getActivityWindow().getActivities().stream()
                .map(this::toActivityDto)
                .collect(Collectors.toList());

        return new BalanceRequest(
                accountId,
                account.getBaselineBalance().getAmount().longValue(),
                activityDtos
        );
    }

    private TransferRequest buildTransferRequest(Account account) {
        Long accountId = account.getId()
                .map(AccountId::getValue)
                .orElse(null);

        List<ActivityDto> activityDtos = account.getActivityWindow().getActivities().stream()
                .map(this::toActivityDto)
                .collect(Collectors.toList());

        return new TransferRequest(
                accountId,
                account.getBaselineBalance().getAmount().longValue(),
                activityDtos
        );
    }

    private ActivityDto toActivityDto(Activity activity) {
        return new ActivityDto(
                activity.getOwnerAccountId().getValue(),
                activity.getSourceAccountId().getValue(),
                activity.getTargetAccountId().getValue(),
                activity.getTimestamp(),
                activity.getMoney().getAmount().longValue()
        );
    }

    private Account reconstructAccount(Account rawAccount, long computedBalance) {
        AccountId accountId = rawAccount.getId().orElse(null);
        // Return an account with zero-activity window and the computed balance as baseline
        return Account.withId(
                accountId,
                Money.of(computedBalance),
                new ActivityWindow(new ArrayList<>())
        );
    }

    private Account reconstructAccountWithActivities(Account original, List<ActivityDto> activityDtos) {
        AccountId accountId = original.getId().orElse(null);

        List<Activity> newActivities = activityDtos.stream()
                .map(dto -> new Activity(
                        new AccountId(dto.ownerAccountId()),
                        new AccountId(dto.sourceAccountId()),
                        new AccountId(dto.targetAccountId()),
                        dto.timestamp(),
                        Money.of(dto.amount())
                ))
                .collect(Collectors.toList());

        return Account.withId(
                accountId,
                original.getBaselineBalance(),
                new ActivityWindow(newActivities)
        );
    }

    // -------------------------------------------------------------------------
    // Request / Response DTOs
    // -------------------------------------------------------------------------

    record BalanceRequest(
            Long accountId,
            long baselineBalance,
            List<ActivityDto> activities
    ) {}

    record BalanceResponse(long balance) {}

    record TransferRequest(
            Long accountId,
            long baselineBalance,
            List<ActivityDto> activities
    ) {}

    record TransferResponse(List<ActivityDto> activities) {}

    record ActivityDto(
            long ownerAccountId,
            long sourceAccountId,
            long targetAccountId,
            LocalDateTime timestamp,
            long amount
    ) {}
}
