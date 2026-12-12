export interface Logger {
  info(message: string): void;
}

export function createLogger(): Logger {
  return {
    info: (message) => console.log("[info]", message),
  };
}
