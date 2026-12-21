package com.example.shortener;

public class NotFoundException extends RuntimeException {
    public NotFoundException() {
        super("Short URL was not found");
    }
}
