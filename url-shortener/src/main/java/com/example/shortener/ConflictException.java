package com.example.shortener;

public class ConflictException extends RuntimeException {
    public ConflictException(String message) {
        super(message);
    }
}
