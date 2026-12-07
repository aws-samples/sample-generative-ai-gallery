// API Configuration
// deploy.sh writes the deployed values into the uploaded copy of this file.
const API_CONFIG = {
    // Production: the ApiUrl stack output, e.g.
    // 'https://<api-id>.execute-api.<region>.amazonaws.com/prod'
    // Local development with ../app.py: 'http://localhost:5000'
    BASE_URL: '',

    ENDPOINTS: {
        IMAGES: '/api/images',
        IMAGE_DETAIL: '/api/images',
        DELETE_IMAGE: '/api/images',
        DELETE_MULTIPLE: '/api/images/delete-multiple'
    }
};

// Sign-in configuration (Amazon Cognito hosted UI)
const AUTH_CONFIG = {
    // CognitoDomain stack output, e.g. 'https://<prefix>.auth.<region>.amazoncognito.com'
    COGNITO_DOMAIN: '',
    // UserPoolClientId stack output
    CLIENT_ID: '',
    // Set to true only when BASE_URL points at the local Flask app on 127.0.0.1.
    // The deployed API always requires a token, whatever this value is.
    LOCAL_DEV_NO_AUTH: false
};

// App Configuration
const APP_CONFIG = {
    DEFAULT_PER_PAGE: 12,
    MAX_PER_PAGE: 50
};
