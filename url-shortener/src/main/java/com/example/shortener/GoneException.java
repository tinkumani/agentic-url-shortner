package com.example.shortener;

public class GoneException extends RuntimeException {
    public GoneException() {
        super("Short URL is inactive or expired");
    }
}
