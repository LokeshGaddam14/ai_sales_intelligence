/// <reference types="vite/client" />

declare const process: {
  env: {
    REACT_APP_API_URL?: string;
    [key: string]: any;
  };
};
