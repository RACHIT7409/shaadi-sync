/** Public API address. Not a secret: every visitor's browser calls it.
 *  VITE_API_URL (Amplify environment variable or .env file) overrides it. */
const DEFAULT_API_URL = "https://6y9bzy0710.execute-api.ap-southeast-2.amazonaws.com";

export const API_URL = ((import.meta.env.VITE_API_URL as string | undefined) || DEFAULT_API_URL).replace(/\/$/, "");
