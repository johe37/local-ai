# JWT Authentication

JWT (JSON Web Tokens) are a stateless authentication mechanism used in modern web applications.

## Structure

A JWT consists of three parts separated by dots:

```
header.payload.signature
```

### Header
Contains the token type and the hashing algorithm used:
```json
{
  "alg": "HS256",
  "typ": "JWT"
}
```

### Payload
Contains claims about the user:
```json
{
  "sub": "1234567890",
  "name": "John Doe",
  "iat": 1516239022,
  "exp": 1516242622
}
```

### Signature
Created by signing the encoded header and payload with a secret key:
```
HMACSHA256(base64UrlEncode(header) + "." + base64UrlEncode(payload), secret)
```

## Security Considerations

- JWTs are **not encrypted** by default, only signed
- The secret key must be kept secure on the server
- Use HTTPS to prevent token interception
- Set appropriate expiration times (exp claim)
- Use refresh tokens for long-lived sessions

## Best Practices

1. Sign tokens with a strong secret key
2. Include an expiration time
3. Validate the signature on every request
4. Store refresh tokens securely (HttpOnly cookies)
5. Implement token rotation for sensitive operations
