# OAuth 2.0 Authentication

OAuth 2.0 is an authorization framework that enables users to grant third-party applications access to their resources without sharing passwords.

## Key Concepts

### Resource Owner
The user who owns the data (e.g., your Google account).

### Client
The application requesting access (e.g., a mobile app).

### Authorization Server
Issues access tokens to the client (e.g., Google's OAuth server).

### Resource Server
Hosts the protected resources (e.g., Google Drive).

## Grant Types

### Authorization Code Flow (Recommended for web apps)
1. User clicks "Sign in with Google"
2. User is redirected to authorization server
3. Authorization server redirects back with authorization code
4. Client exchanges code for access token
5. Client uses access token to access resources

### Client Credentials Flow
Used for server-to-server authentication without user involvement. The client authenticates directly with the authorization server.

### Implicit Flow (Deprecated)
Legacy flow where tokens are returned directly in the redirect URL. No longer recommended due to security concerns.

## Security Best Practices

- Always use HTTPS
- Validate redirect URLs to prevent authorization code interception
- Use PKCE (Proof Key for Public Clients) for mobile and SPA applications
- Implement proper token expiration and refresh mechanisms
- Store refresh tokens securely (never in localStorage)
