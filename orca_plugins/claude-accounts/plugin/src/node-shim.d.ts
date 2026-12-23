// Only the Node pieces this plugin uses, so `tsc` needs no packages.
declare module 'node:http' {
  type Incoming = {
    statusCode?: number
    setEncoding(enc: 'utf8'): void
    on(event: 'data', fn: (chunk: string) => void): void
    on(event: 'end', fn: () => void): void
    on(event: 'error', fn: (e: Error) => void): void
  }
  type ClientRequest = {
    on(event: 'error', fn: (e: Error) => void): void
    on(event: 'close', fn: () => void): void
    destroy(error?: Error): void
    end(body?: string): void
  }
  type Server = { listen(port: number, host: string, done: () => void): void; address(): { port: number }; close(): void; closeAllConnections(): void }
  export function createServer(fn: (req: unknown, res: { end(body?: string): void }) => void): Server
  export function request(url: string, options: { method: string; headers: Record<string, string>; agent: false }, callback: (res: Incoming) => void): ClientRequest
}
declare module 'node:fs/promises' {
  export function readFile(path: string, encoding: 'utf8'): Promise<string>
  export function unlink(path: string): Promise<void>
  export function writeFile(path: string, data: string, encoding: 'utf8'): Promise<void>
  export function mkdtemp(prefix: string): Promise<string>
  export function rm(path: string, options: { recursive: boolean }): Promise<void>
  export function rename(from: string, to: string): Promise<void>
}
declare module 'node:os' {
  export function tmpdir(): string
}
declare module 'node:path' {
  export function join(...parts: string[]): string
}
declare module 'node:child_process' {
  export function spawn(command: string, args: string[], options: { windowsHide: boolean; stdio: 'ignore' }): {
    on(event: 'error', fn: (e: Error) => void): void
    on(event: 'exit', fn: (code: number | null) => void): void
    kill(): void
  }
}
declare const process: { env: Record<string, string | undefined> }
