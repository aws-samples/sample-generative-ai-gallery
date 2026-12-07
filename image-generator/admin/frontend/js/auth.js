// Sign-in for the admin panel with the Amazon Cognito hosted UI
// (OAuth 2.0 authorization code flow with PKCE). The API Gateway Cognito authorizer
// validates the ID token on every request; this file only obtains and attaches it.
class AdminAuth {
    constructor(config) {
        this.config = config;
        this.storageKey = 'bedrockGalleryAdminAuth';
    }

    get redirectUri() {
        return `${window.location.origin}/`;
    }

    base64Url(bytes) {
        let binary = '';
        bytes.forEach((b) => { binary += String.fromCharCode(b); });
        return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
    }

    randomString(byteLength) {
        return this.base64Url(crypto.getRandomValues(new Uint8Array(byteLength)));
    }

    async codeChallenge(verifier) {
        const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier));
        return this.base64Url(new Uint8Array(digest));
    }

    readSession() {
        try {
            return JSON.parse(sessionStorage.getItem(this.storageKey)) || {};
        } catch (e) {
            return {};
        }
    }

    writeSession(session) {
        sessionStorage.setItem(this.storageKey, JSON.stringify(session));
    }

    getIdToken() {
        const { idToken, expiresAt } = this.readSession();
        // Treat the token as expired one minute early to avoid mid-request expiry.
        if (idToken && expiresAt && Date.now() < expiresAt - 60 * 1000) {
            return idToken;
        }
        return null;
    }

    async signIn() {
        const verifier = this.randomString(64);
        const state = this.randomString(32);
        this.writeSession({
            verifier,
            state,
            returnTo: window.location.pathname + window.location.search
        });

        const params = new URLSearchParams({
            response_type: 'code',
            client_id: this.config.CLIENT_ID,
            redirect_uri: this.redirectUri,
            scope: 'openid email',
            state,
            code_challenge_method: 'S256',
            code_challenge: await this.codeChallenge(verifier)
        });
        window.location.assign(`${this.config.COGNITO_DOMAIN}/oauth2/authorize?${params}`);
    }

    async handleCallback() {
        const params = new URLSearchParams(window.location.search);
        const code = params.get('code');
        if (!code) {
            return false;
        }

        const { verifier, state, returnTo } = this.readSession();
        sessionStorage.removeItem(this.storageKey);
        if (!verifier || params.get('state') !== state) {
            throw new Error('Sign-in state mismatch. Please sign in again.');
        }

        const response = await fetch(`${this.config.COGNITO_DOMAIN}/oauth2/token`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: new URLSearchParams({
                grant_type: 'authorization_code',
                client_id: this.config.CLIENT_ID,
                code,
                redirect_uri: this.redirectUri,
                code_verifier: verifier
            })
        });
        if (!response.ok) {
            throw new Error(`Token request failed with status ${response.status}`);
        }

        const tokens = await response.json();
        this.writeSession({
            idToken: tokens.id_token,
            expiresAt: Date.now() + tokens.expires_in * 1000
        });

        // Drop the code from the address bar and return to the page that started sign-in.
        window.history.replaceState({}, document.title, returnTo || '/');
        return true;
    }

    // Resolves once the user has a valid token; otherwise redirects to the hosted UI.
    async ensureSignedIn() {
        if (this.config.LOCAL_DEV_NO_AUTH) {
            return;
        }
        if (!this.config.COGNITO_DOMAIN || !this.config.CLIENT_ID) {
            throw new Error('AUTH_CONFIG is not set. See the admin README.');
        }
        await this.handleCallback();
        if (!this.getIdToken()) {
            await this.signIn();
            // The page is navigating away; never resolve so the app does not start.
            await new Promise(() => {});
        }
    }

    getAuthHeaders() {
        if (this.config.LOCAL_DEV_NO_AUTH) {
            return {};
        }
        const idToken = this.getIdToken();
        return idToken ? { Authorization: idToken } : {};
    }

    signOut() {
        sessionStorage.removeItem(this.storageKey);
        const params = new URLSearchParams({
            client_id: this.config.CLIENT_ID,
            logout_uri: this.redirectUri
        });
        window.location.assign(`${this.config.COGNITO_DOMAIN}/logout?${params}`);
    }
}

const auth = new AdminAuth(AUTH_CONFIG);
