package io.reflectoring.buckpal.adapter.out.persistence;

import org.junit.jupiter.api.Test;
import org.springframework.context.annotation.Profile;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Verifies that {@link NoOpAccountLock} is annotated with {@code @Profile("test")}
 * so it is never registered as a Spring bean in non-test profiles.
 */
class NoOpAccountLockProfileTest {

    @Test
    void noOpAccountLockShouldBeRestrictedToTestProfile() {
        Profile profileAnnotation = NoOpAccountLock.class.getAnnotation(Profile.class);

        assertThat(profileAnnotation)
                .as("NoOpAccountLock must carry @Profile to prevent production registration")
                .isNotNull();

        assertThat(profileAnnotation.value())
                .as("NoOpAccountLock @Profile must include \"test\"")
                .contains("test");
    }
}
