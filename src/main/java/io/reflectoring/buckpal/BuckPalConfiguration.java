package io.reflectoring.buckpal;

import io.reflectoring.buckpal.adapter.out.persistence.NoOpAccountLock;
import io.reflectoring.buckpal.application.domain.service.MoneyTransferProperties;
import io.reflectoring.buckpal.application.domain.model.Money;
import io.reflectoring.buckpal.application.port.out.AccountLock;
import org.springframework.boot.autoconfigure.condition.ConditionalOnMissingBean;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
@EnableConfigurationProperties(BuckPalConfigurationProperties.class)
public class BuckPalConfiguration {

  /**
   * Adds a use-case-specific {@link MoneyTransferProperties} object to the application context. The properties
   * are read from the Spring-Boot-specific {@link BuckPalConfigurationProperties} object.
   */
  @Bean
  public MoneyTransferProperties moneyTransferProperties(BuckPalConfigurationProperties buckPalConfigurationProperties){
    return new MoneyTransferProperties(Money.of(buckPalConfigurationProperties.getTransferThreshold()));
  }

  /**
   * Fallback {@link AccountLock} bean used when no other implementation (e.g. RedisAccountLock)
   * is present in the application context.  Registering it here — rather than via {@code @Component}
   * on {@link NoOpAccountLock} — keeps the class out of the component scan so that a future
   * {@code @Component}-annotated implementation can be added without causing an
   * {@code NoUniqueBeanDefinitionException}.
   */
  @Bean
  @ConditionalOnMissingBean(AccountLock.class)
  public AccountLock noOpAccountLock() {
    return new NoOpAccountLock();
  }

}
