package io.reflectoring.buckpal.application.domain.service;

/**
 * Exception thrown when an account has insufficient funds to complete a transfer.
 */
public class InsufficientFundsException extends RuntimeException {

    public InsufficientFundsException() {
        super("Insufficient funds to complete the transfer.");
    }

    public InsufficientFundsException(String message) {
        super(message);
    }

}
