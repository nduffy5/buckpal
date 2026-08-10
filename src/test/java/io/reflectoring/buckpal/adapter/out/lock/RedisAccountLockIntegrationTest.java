package io.reflectoring.buckpal.adapter.out.lock;

import io.reflectoring.buckpal.application.domain.model.Account.AccountId;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Integration test for {@link RedisAccountLock} verifying that concurrent lock
 * acquisitions on the same account are properly serialised.
 *
 * <p>This test spins up the full Spring application context (using the {@code test}
 * profile) and exercises the lock from multiple threads simultaneously.  No external
 * Redis server is required because {@link RedisAccountLock} uses an in-process
 * {@link java.util.concurrent.locks.ReentrantLock} map.
 */
@SpringBootTest
@ActiveProfiles("test")
class RedisAccountLockIntegrationTest {

    @Autowired
    private RedisAccountLock redisAccountLock;

    /**
     * Verifies that when {@code N} threads all try to lock the same account at the
     * same time, the critical section is entered exactly once per thread (i.e. the
     * operations are serialised and no two threads overlap).
     */
    @Test
    void concurrentLocks_areSerialised() throws InterruptedException {
        AccountId accountId = new AccountId(100L);
        int threadCount = 5;

        List<String> executionOrder = Collections.synchronizedList(new ArrayList<>());
        CountDownLatch startLatch = new CountDownLatch(1);
        CountDownLatch doneLatch = new CountDownLatch(threadCount);

        ExecutorService executor = Executors.newFixedThreadPool(threadCount);

        for (int i = 0; i < threadCount; i++) {
            final int threadIndex = i;
            executor.submit(() -> {
                try {
                    startLatch.await();
                    redisAccountLock.lockAccount(accountId);
                    try {
                        executionOrder.add("start-" + threadIndex);
                        // Simulate a short critical section
                        Thread.sleep(10);
                        executionOrder.add("end-" + threadIndex);
                    } finally {
                        redisAccountLock.releaseAccount(accountId);
                    }
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                } finally {
                    doneLatch.countDown();
                }
            });
        }

        startLatch.countDown(); // release all threads simultaneously
        boolean finished = doneLatch.await(30, TimeUnit.SECONDS);

        executor.shutdown();

        assertThat(finished)
                .as("All threads should complete within the timeout")
                .isTrue();

        assertThat(executionOrder)
                .as("Each thread should have both a start and end entry")
                .hasSize(threadCount * 2);

        // Verify serialisation: every "start-N" must be immediately followed by "end-N"
        for (int i = 0; i < executionOrder.size(); i += 2) {
            String start = executionOrder.get(i);
            String end = executionOrder.get(i + 1);
            assertThat(start).startsWith("start-");
            String threadId = start.substring("start-".length());
            assertThat(end).isEqualTo("end-" + threadId);
        }
    }

    /**
     * Verifies that different accounts can be locked concurrently without blocking
     * each other.
     */
    @Test
    void differentAccounts_canBeLocked_concurrently() throws InterruptedException {
        int threadCount = 5;
        CountDownLatch startLatch = new CountDownLatch(1);
        CountDownLatch doneLatch = new CountDownLatch(threadCount);
        List<Throwable> errors = Collections.synchronizedList(new ArrayList<>());

        ExecutorService executor = Executors.newFixedThreadPool(threadCount);

        for (int i = 0; i < threadCount; i++) {
            final AccountId accountId = new AccountId((long) (200 + i));
            executor.submit(() -> {
                try {
                    startLatch.await();
                    redisAccountLock.lockAccount(accountId);
                    try {
                        Thread.sleep(50); // hold the lock briefly
                    } finally {
                        redisAccountLock.releaseAccount(accountId);
                    }
                } catch (Exception e) {
                    errors.add(e);
                } finally {
                    doneLatch.countDown();
                }
            });
        }

        startLatch.countDown();
        boolean finished = doneLatch.await(10, TimeUnit.SECONDS);
        executor.shutdown();

        assertThat(finished)
                .as("All threads should complete quickly when locking different accounts")
                .isTrue();
        assertThat(errors).isEmpty();
    }
}
