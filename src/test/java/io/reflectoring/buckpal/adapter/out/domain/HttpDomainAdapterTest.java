package io.reflectoring.buckpal.adapter.out.domain;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import com.fasterxml.jackson.datatype.jsr310.JavaTimeModule;
import io.reflectoring.buckpal.application.domain.model.Account;
import io.reflectoring.buckpal.application.domain.model.Account.AccountId;
import io.reflectoring.buckpal.application.domain.model.Activity;
import io.reflectoring.buckpal.application.domain.model.ActivityWindow;
import io.reflectoring.buckpal.application.domain.model.Money;
import io.reflectoring.buckpal.application.domain.service.InsufficientFundsException;
import io.reflectoring.buckpal.application.domain.service.ThresholdExceededException;
import io.reflectoring.buckpal.application.port.out.LoadAccountPort;
import io.reflectoring.buckpal.application.port.out.UpdateAccountStatePort;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.converter.json.MappingJackson2HttpMessageConverter;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestTemplate;

import java.time.LocalDateTime;
import java.util.List;

import static io.reflectoring.buckpal.common.AccountTestData.defaultAccount;
import static io.reflectoring.buckpal.common.ActivityTestData.defaultActivity;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.BDDMockito.then;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withStatus;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;

@ExtendWith(MockitoExtension.class)
class HttpDomainAdapterTest {

    private static final String DOMAIN_SERVICE_URL = "http://localhost:8081";

    private RestTemplate restTemplate;
    private MockRestServiceServer mockServer;
    private ObjectMapper objectMapper;

    @Mock
    private LoadAccountPort delegateLoadPort;

    @Mock
    private UpdateAccountStatePort delegateUpdatePort;

    private HttpDomainAdapter adapterUnderTest;

    @BeforeEach
    void setUp() {
        // Configure ObjectMapper with JavaTimeModule for LocalDateTime support
        objectMapper = new ObjectMapper();
        objectMapper.registerModule(new JavaTimeModule());
        objectMapper.disable(SerializationFeature.WRITE_DATES_AS_TIMESTAMPS);

        // Configure RestTemplate with the same ObjectMapper
        MappingJackson2HttpMessageConverter converter = new MappingJackson2HttpMessageConverter(objectMapper);
        restTemplate = new RestTemplate(List.of(converter));

        mockServer = MockRestServiceServer.createServer(restTemplate);

        adapterUnderTest = new HttpDomainAdapter(
                restTemplate,
                DOMAIN_SERVICE_URL,
                delegateLoadPort,
                delegateUpdatePort
        );
    }

    // -------------------------------------------------------------------------
    // loadAccount tests
    // -------------------------------------------------------------------------

    @Test
    void loadAccount_callsPythonBalanceEndpointAndReturnsReconstructedAccount() throws Exception {
        // given
        AccountId accountId = new AccountId(42L);
        LocalDateTime baselineDate = LocalDateTime.of(2024, 1, 1, 0, 0);

        Account rawAccount = defaultAccount()
                .withAccountId(accountId)
                .withBaselineBalance(Money.of(500L))
                .withActivityWindow(new ActivityWindow(
                        defaultActivity().withMoney(Money.of(100L)).build()))
                .build();

        given(delegateLoadPort.loadAccount(eq(accountId), eq(baselineDate)))
                .willReturn(rawAccount);

        // Python service returns a computed balance
        BalanceResponse balanceResponse = new BalanceResponse(600L);
        mockServer.expect(requestTo(DOMAIN_SERVICE_URL + "/balance"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withSuccess(
                        objectMapper.writeValueAsString(balanceResponse),
                        MediaType.APPLICATION_JSON));

        // when
        Account result = adapterUnderTest.loadAccount(accountId, baselineDate);

        // then
        mockServer.verify();
        assertThat(result).isNotNull();
        assertThat(result.getId()).isPresent();
        assertThat(result.getId().get()).isEqualTo(accountId);
        assertThat(result.calculateBalance()).isEqualTo(Money.of(600L));
    }

    @Test
    void loadAccount_whenPythonReturns409_throwsInsufficientFundsException() throws Exception {
        // given
        AccountId accountId = new AccountId(42L);
        LocalDateTime baselineDate = LocalDateTime.of(2024, 1, 1, 0, 0);

        Account rawAccount = defaultAccount()
                .withAccountId(accountId)
                .withBaselineBalance(Money.of(100L))
                .withActivityWindow(new ActivityWindow(List.of()))
                .build();

        given(delegateLoadPort.loadAccount(eq(accountId), eq(baselineDate)))
                .willReturn(rawAccount);

        mockServer.expect(requestTo(DOMAIN_SERVICE_URL + "/balance"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withStatus(HttpStatus.CONFLICT));

        // when / then
        assertThatThrownBy(() -> adapterUnderTest.loadAccount(accountId, baselineDate))
                .isInstanceOf(InsufficientFundsException.class);

        mockServer.verify();
    }

    @Test
    void loadAccount_whenPythonReturns422_throwsThresholdExceededException() throws Exception {
        // given
        AccountId accountId = new AccountId(42L);
        LocalDateTime baselineDate = LocalDateTime.of(2024, 1, 1, 0, 0);

        Account rawAccount = defaultAccount()
                .withAccountId(accountId)
                .withBaselineBalance(Money.of(100L))
                .withActivityWindow(new ActivityWindow(List.of()))
                .build();

        given(delegateLoadPort.loadAccount(eq(accountId), eq(baselineDate)))
                .willReturn(rawAccount);

        mockServer.expect(requestTo(DOMAIN_SERVICE_URL + "/balance"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withStatus(HttpStatus.UNPROCESSABLE_ENTITY));

        // when / then
        assertThatThrownBy(() -> adapterUnderTest.loadAccount(accountId, baselineDate))
                .isInstanceOf(ThresholdExceededException.class);

        mockServer.verify();
    }

    // -------------------------------------------------------------------------
    // updateActivities tests
    // -------------------------------------------------------------------------

    @Test
    void updateActivities_callsPythonTransferEndpointAndDelegatesToJpa() throws Exception {
        // given
        Account account = defaultAccount()
                .withAccountId(new AccountId(42L))
                .withBaselineBalance(Money.of(1000L))
                .withActivityWindow(new ActivityWindow(
                        defaultActivity().withMoney(Money.of(200L)).build()))
                .build();

        // Python service returns new activities
        Activity sourceActivity = defaultActivity().withMoney(Money.of(200L)).build();
        TransferResponse transferResponse = new TransferResponse(
                List.of(new ActivityDto(
                        sourceActivity.getOwnerAccountId().getValue(),
                        sourceActivity.getSourceAccountId().getValue(),
                        sourceActivity.getTargetAccountId().getValue(),
                        sourceActivity.getTimestamp(),
                        sourceActivity.getMoney().getAmount().longValue()
                ))
        );

        mockServer.expect(requestTo(DOMAIN_SERVICE_URL + "/transfer"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withSuccess(
                        objectMapper.writeValueAsString(transferResponse),
                        MediaType.APPLICATION_JSON));

        // when
        adapterUnderTest.updateActivities(account);

        // then
        mockServer.verify();
        then(delegateUpdatePort).should().updateActivities(any(Account.class));
    }

    @Test
    void updateActivities_whenPythonReturns409_throwsInsufficientFundsException() throws Exception {
        // given
        Account account = defaultAccount()
                .withAccountId(new AccountId(42L))
                .withBaselineBalance(Money.of(100L))
                .withActivityWindow(new ActivityWindow(
                        defaultActivity().withMoney(Money.of(200L)).build()))
                .build();

        mockServer.expect(requestTo(DOMAIN_SERVICE_URL + "/transfer"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withStatus(HttpStatus.CONFLICT));

        // when / then
        assertThatThrownBy(() -> adapterUnderTest.updateActivities(account))
                .isInstanceOf(InsufficientFundsException.class);

        mockServer.verify();
    }

    @Test
    void updateActivities_whenPythonReturns422_throwsThresholdExceededException() throws Exception {
        // given
        Account account = defaultAccount()
                .withAccountId(new AccountId(42L))
                .withBaselineBalance(Money.of(100L))
                .withActivityWindow(new ActivityWindow(
                        defaultActivity().withMoney(Money.of(200L)).build()))
                .build();

        mockServer.expect(requestTo(DOMAIN_SERVICE_URL + "/transfer"))
                .andExpect(method(HttpMethod.POST))
                .andRespond(withStatus(HttpStatus.UNPROCESSABLE_ENTITY));

        // when / then
        assertThatThrownBy(() -> adapterUnderTest.updateActivities(account))
                .isInstanceOf(ThresholdExceededException.class);

        mockServer.verify();
    }

    // -------------------------------------------------------------------------
    // Helper DTOs for test assertions (mirror the adapter's internal DTOs)
    // -------------------------------------------------------------------------

    record BalanceResponse(long balance) {}

    record TransferResponse(List<ActivityDto> activities) {}

    record ActivityDto(
            long ownerAccountId,
            long sourceAccountId,
            long targetAccountId,
            LocalDateTime timestamp,
            long amount
    ) {}
}
