package io.reflectoring.buckpal.adapter.out.persistence;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.context.ApplicationContext;
import org.springframework.stereotype.Component;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Verifies that NoOpAccountLock is NOT registered via Spring's component scan
 * (i.e. it carries no {@code @Component} stereotype annotation), so it cannot
 * cause an ambiguous-bean conflict with a future AccountLock implementation
 * such as RedisAccountLock.
 *
 * <p>The Spring context must still start successfully — meaning an AccountLock
 * bean is available through some other means (e.g. an explicit {@code @Bean}
 * method with {@code @ConditionalOnMissingBean}).
 */
@SpringBootTest
class NoOpAccountLockNotABeanTest {

    @Autowired
    private ApplicationContext applicationContext;

    @Test
    void noOpAccountLockClassMustNotCarryComponentAnnotation() {
        assertThat(NoOpAccountLock.class.isAnnotationPresent(Component.class))
                .as("NoOpAccountLock must not be annotated with @Component "
                        + "so it is excluded from Spring's component scan")
                .isFalse();
    }

    @Test
    void springContextLoadsSuccessfully() {
        // If the context failed to start, this test would not even reach this line.
        // This assertion confirms the context is healthy and an AccountLock bean exists.
        assertThat(applicationContext).isNotNull();
        assertThat(applicationContext.getBeansOfType(
                io.reflectoring.buckpal.application.port.out.AccountLock.class))
                .as("Exactly one AccountLock bean must be present in the context")
                .hasSize(1);
    }
}
