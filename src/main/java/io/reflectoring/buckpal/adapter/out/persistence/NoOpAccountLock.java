package io.reflectoring.buckpal.adapter.out.persistence;

import io.reflectoring.buckpal.application.port.out.AccountLock;
import io.reflectoring.buckpal.application.domain.model.Account.AccountId;

/**
 * No-op stub implementation of {@link AccountLock}.
 * <p>
 * This class is intentionally <em>not</em> annotated with {@code @Component} so that it is
 * excluded from Spring's component scan.  It is registered as a fallback bean via
 * {@code BuckPalConfiguration#noOpAccountLock()} using {@code @ConditionalOnMissingBean},
 * which means a real implementation (e.g. {@code RedisAccountLock}) annotated with
 * {@code @Component} will automatically take precedence without any ambiguous-bean conflict.
 * <p>
 * Preserved as documentation of the original stub; may also be wired explicitly in local /
 * no-Redis test profiles if needed.
 */
public class NoOpAccountLock implements AccountLock {

	@Override
	public void lockAccount(AccountId accountId) {
		// do nothing
	}

	@Override
	public void releaseAccount(AccountId accountId) {
		// do nothing
	}

}
