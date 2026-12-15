/** Browser client for NCALayer, the local app that signs with a Kazakh ЭЦП (NUC RK) key.
 *  shortcut: protocol (module/method/args, code "200") follows the public NCALayer docs but is unverified
 *  against a real install; confirm with a НУЦ test key before the pilot relies on it. */

const URL = 'wss://127.0.0.1:13579/';
const TIMEOUT_MS = 120_000; // the user types a key password in NCALayer's own window

export type NcaErrorCode = 'not_running' | 'cancelled' | 'failed';

export class NcaError extends Error {
  constructor(
    readonly code: NcaErrorCode,
    message: string,
  ) {
    super(message);
  }
}

const toBase64 = (text: string) => {
  const bytes = new TextEncoder().encode(text);
  let binary = '';
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary);
};

/** Sign `text` as detached CAdES with a key the user picks in NCALayer; returns the CMS as base64. */
export function signWithNcaLayer(text: string): Promise<string> {
  return new Promise((resolve, reject) => {
    let socket: WebSocket;
    try {
      socket = new WebSocket(URL);
    } catch {
      reject(new NcaError('not_running', 'NCALayer is not reachable'));
      return;
    }
    let opened = false;
    const timer = setTimeout(() => {
      socket.close();
      reject(new NcaError('failed', 'NCALayer did not answer in time'));
    }, TIMEOUT_MS);
    const finish = (done: () => void) => {
      clearTimeout(timer);
      socket.close();
      done();
    };
    socket.onopen = () => {
      opened = true;
      socket.send(
        JSON.stringify({
          module: 'kz.gov.pki.knca.commonUtils',
          method: 'createCAdESFromBase64',
          args: ['PKCS12', 'SIGNATURE', toBase64(text), false],
        }),
      );
    };
    socket.onmessage = (event) => {
      let reply: { code?: string; message?: string; responseObject?: string };
      try {
        reply = JSON.parse(String(event.data));
      } catch {
        return finish(() => reject(new NcaError('failed', 'NCALayer sent an unreadable reply')));
      }
      if (reply.code === undefined) return; // version/hello message sent on connect, not our answer
      if (reply.code === '200' && reply.responseObject) {
        finish(() => resolve(reply.responseObject as string));
      } else if (reply.code === '500' && /cancel|отмен/i.test(reply.message ?? '')) {
        finish(() => reject(new NcaError('cancelled', 'Signing was cancelled')));
      } else {
        finish(() => reject(new NcaError('failed', reply.message ?? 'NCALayer refused to sign')));
      }
    };
    socket.onclose = () => {
      if (opened) finish(() => reject(new NcaError('failed', 'NCALayer closed the connection')));
    };
    socket.onerror = () => {
      if (!opened) finish(() => reject(new NcaError('not_running', 'NCALayer is not running')));
    };
  });
}
