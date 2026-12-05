import { Logger } from '../utils/Logger.js';

export class PortalError extends Error {
  constructor(
    message: string,
    readonly status: number | null,
    readonly detail?: string,
  ) {
    super(message);
  }
}

const RETRYABLE = new Set([502, 503, 504]);

/** Cliente HTTP da API do portal Django (`/api/v1/`), com token de serviço, timeout e retry. */
export class PortalClient {
  private readonly logger = new Logger('PortalClient');
  private readonly baseUrl: string;

  constructor(
    baseUrl: string,
    private readonly token: string,
    private readonly timeoutMs = 10_000,
    private readonly retries = 2,
  ) {
    this.baseUrl = baseUrl.replace(/\/+$/, '');
  }

  get<T>(path: string): Promise<T> {
    return this.request<T>('GET', path);
  }

  post<T>(path: string, body: unknown): Promise<T> {
    return this.request<T>('POST', path, body);
  }

  patch<T>(path: string, body: unknown): Promise<T> {
    return this.request<T>('PATCH', path, body);
  }

  private async request<T>(method: string, path: string, body?: unknown): Promise<T> {
    const url = `${this.baseUrl}${path}`;
    let lastError: unknown;
    for (let attempt = 0; attempt <= this.retries; attempt++) {
      if (attempt > 0) await new Promise((r) => setTimeout(r, 400 * 2 ** (attempt - 1)));
      try {
        const res = await fetch(url, {
          method,
          headers: {
            Authorization: `Bearer ${this.token}`,
            Accept: 'application/json',
            ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
          },
          body: body !== undefined ? JSON.stringify(body) : undefined,
          signal: AbortSignal.timeout(this.timeoutMs),
        });
        const text = await res.text();
        const data: unknown = text ? JSON.parse(text) : null;
        if (res.ok) return data as T;
        const detail = PortalClient.detail(data);
        if (RETRYABLE.has(res.status) && attempt < this.retries) {
          lastError = new PortalError(`Portal respondeu ${res.status}`, res.status, detail);
          continue;
        }
        throw new PortalError(`Portal respondeu ${res.status} em ${method} ${path}`, res.status, detail);
      } catch (err) {
        if (err instanceof PortalError) throw err;
        lastError = err;
        this.logger.warn(`Falha ao chamar o portal (${method} ${path}), tentativa ${attempt + 1}: ${String(err)}`);
      }
    }
    throw new PortalError(`Portal indisponível (${method} ${path}): ${String(lastError)}`, null);
  }

  private static detail(data: unknown): string | undefined {
    if (data && typeof data === 'object' && 'detail' in data) return String((data as { detail: unknown }).detail);
    return data ? JSON.stringify(data).slice(0, 300) : undefined;
  }
}
