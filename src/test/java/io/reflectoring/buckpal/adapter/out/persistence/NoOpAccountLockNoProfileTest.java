package io.reflectoring.buckpal.adapter.out.persistence;

import io.reflectoring.buckpal.application.port.out.AccountLock;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.NoSuchBeanDefinitionException;
import org.springframework.context.annotation.AnnotationConfigApplicationContext;
import org.springframework.context.annotation.ClassPathScanningCandidateComponentProvider;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;
import org.springframework.core.type.filter.AssignableTypeFilter;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

/**
 * Verifies that {@link NoOpAccountLock} is NOT registered as a bean when the
 * "test" Spring profile is NOT active, confirming that @Profile("test") prevents
 * production registration.
 *
 * <p>Uses a Spring {@link AnnotationConfigApplicationContext} with only
 * {@link NoOpAccountLock} registered (via its class directly) so that no JPA
 * infrastructure is needed.
 */
class NoOpAccountLockNoProfileTest {

    /**
     * Registers only NoOpAccountLock as a candidate bean definition so that
     * Spring's profile filtering can be exercised without pulling in JPA adapters.
     */
    private AnnotationConfigApplicationContext buildContext(String... activeProfiles) {
        AnnotationConfigApplicationContext ctx = new AnnotationConfigApplicationContext();
        if (activeProfiles.length > 0) {
            ctx.getEnvironment().setActiveProfiles(activeProfiles);
        }
        // Register the class directly — Spring will honour @Profile and @Component
        ctx.register(NoOpAccountLock.class);
        ctx.refresh();
        return ctx;
    }

    @Test
    void noOpAccountLockShouldNotBeRegisteredWithoutTestProfile() {
        // Create a context WITHOUT the "test" profile active (simulates production)
        AnnotationConfigApplicationContext ctx = buildContext(/* no profiles */);

        try {
            assertThatThrownBy(() -> ctx.getBean(AccountLock.class))
                    .as("AccountLock bean must not exist when 'test' profile is inactive")
                    .isInstanceOf(NoSuchBeanDefinitionException.class);
        } finally {
            ctx.close();
        }
    }

    @Test
    void noOpAccountLockShouldBeRegisteredWithTestProfile() {
        // Create a context WITH the "test" profile active
        AnnotationConfigApplicationContext ctx = buildContext("test");

        try {
            AccountLock bean = ctx.getBean(AccountLock.class);
            assertThat(bean)
                    .as("AccountLock bean must exist when 'test' profile is active")
                    .isNotNull()
                    .isInstanceOf(NoOpAccountLock.class);
        } finally {
            ctx.close();
        }
    }
}
