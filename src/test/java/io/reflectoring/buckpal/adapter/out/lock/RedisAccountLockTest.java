package io.reflectoring.buckpal.adapter.out.lock;

import io.reflectoring.buckpal.application.domain.model.Account.AccountId;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

/**
 * Unit tests for {@link RedisAccountLock}.
 *
 * <p>Verifies that the lock correctly serialises access to a single account and
 * that releasing a lock that was never acquired is a no-op.
 */
class RedisAccountLockTest {

    private RedisAccountLock lock;

    @BeforeEach
    void setUp() {
        RedisConfigProperties props = new RedisConfigProperties();
        props.getLock().setWaitSeconds(1);
        props.getLock().setLeaseSeconds(30);
        lock = new RedisAccountLock(props);
    }

    @Test
    void lockAndRelease_succeeds() {
        AccountId accountId = new AccountId(1L);

        lock.lockAccount(accountId);
        lock.releaseAccount(accountId);
        // No exception means success
    }

    @Test
    void lockTwiceFromSameThread_succeedsForReentrantLock() {
        AccountId accountId = new AccountId(2L);

        // ReentrantLock allows the same thread to lock multiple times
        lock.lockAccount(accountId);
        lock.lockAccount(accountId);
        lock.releaseAccount(accountId);
        lock.releaseAccount(accountId);
    }

    @Test
    void releaseWithoutLock_isNoOp() {
        AccountId accountId = new AccountId(3L);
        // Should not throw
        lock.releaseAccount(accountId);
    }

    @Test
    void lockTimeout_throwsIllegalStateException() throws InterruptedException {
        AccountId accountId = new AccountId(4L);

        // Lock from the current thread
        lock.lockAccount(accountId);

        // Try to lock from another thread — should time out
        Thread[] holder = new Thread[1];
        Throwable[] caught = new Throwable[1];

        Thread other = new Thread(() -> {
            try {
                lock.lockAccount(accountId);
            } catch (IllegalStateException e) {
                caught[0] = e;
            }
        });
        other.start();
        other.join(5_000);

        assertThat(caught[0])
                .as("Second thread should fail to acquire the lock within the wait period")
                .isNotNull()
                .isInstanceOf(IllegalStateException.class);

        lock.releaseAccount(accountId);
    }
}
