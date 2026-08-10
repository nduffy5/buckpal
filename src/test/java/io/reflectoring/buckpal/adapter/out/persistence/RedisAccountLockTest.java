package io.reflectoring.buckpal.adapter.out.persistence;

import java.util.concurrent.TimeUnit;

import io.reflectoring.buckpal.application.domain.model.Account.AccountId;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.redisson.api.RLock;
import org.redisson.api.RedissonClient;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyLong;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class RedisAccountLockTest {

    @Mock
    RedissonClient redissonClient;

    @Mock
    RLock rLock;

    @InjectMocks
    RedisAccountLock lock;

    /**
     * (a) lockAccount calls tryLock on the correct RLock key with a finite wait and lease time.
     */
    @Test
    void lockAccount_acquiresLockWithCorrectKey() throws InterruptedException {
        AccountId id = new AccountId(42L);
        when(redissonClient.getLock("buckpal:account-lock:42")).thenReturn(rLock);
        when(rLock.tryLock(anyLong(), anyLong(), any(TimeUnit.class))).thenReturn(true);

        lock.lockAccount(id);

        verify(redissonClient).getLock("buckpal:account-lock:42");
        verify(rLock).tryLock(anyLong(), anyLong(), any(TimeUnit.class));
    }

    /**
     * (b) releaseAccount calls unlock only when isHeldByCurrentThread() returns true.
     */
    @Test
    void releaseAccount_unlocksWhenHeldByCurrentThread() {
        AccountId id = new AccountId(7L);
        when(redissonClient.getLock("buckpal:account-lock:7")).thenReturn(rLock);
        when(rLock.isHeldByCurrentThread()).thenReturn(true);

        lock.releaseAccount(id);

        verify(rLock).unlock();
    }

    /**
     * (c) releaseAccount does NOT call unlock when isHeldByCurrentThread() returns false (safe-release).
     */
    @Test
    void releaseAccount_doesNotUnlockWhenNotHeldByCurrentThread() {
        AccountId id = new AccountId(99L);
        when(redissonClient.getLock("buckpal:account-lock:99")).thenReturn(rLock);
        when(rLock.isHeldByCurrentThread()).thenReturn(false);

        lock.releaseAccount(id);

        verify(rLock, never()).unlock();
    }
}
