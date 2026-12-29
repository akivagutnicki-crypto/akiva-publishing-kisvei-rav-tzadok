// One server-side key pair for the Reader. Only the public half is exposed.
// Media is provisioned by committing an RSA-OAEP envelope for the playback service.
const options = { name: 'RSA-OAEP', hash: 'SHA-256' };
export class TosfosPlayback {
  constructor(state) {
    state.blockConcurrencyWhile(async () => {
      let pair = await state.storage.get('v1');
      if (!pair) {
        const keys = await crypto.subtle.generateKey({
          ...options, modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1])
        }, true, ['encrypt', 'decrypt']);
        pair = { public: await crypto.subtle.exportKey('spki', keys.publicKey),
                 private: await crypto.subtle.exportKey('pkcs8', keys.privateKey) };
        await state.storage.put('v1', pair);
      }
      this.publicKey = btoa(String.fromCharCode(...new Uint8Array(pair.public)));
      this.privateKey = await crypto.subtle.importKey('pkcs8', pair.private, options, false, ['decrypt']);
    });
  }
  async fetch(request) {
    const path = new URL(request.url).pathname;
    if (path === '/public') return new Response(this.publicKey, {headers: {'Content-Type': 'text/plain'}});
    return new Response(null, {status: 404});
  }
}

export function playback(request, env) {
  if (!env.TOSFOS_PLAYBACK || request.method !== 'GET' || new URL(request.url).pathname !== '/tosfos-playback/public')
    return new Response(null, {status: 404});
  const ns = env.TOSFOS_PLAYBACK;
  return ns.get(ns.idFromName('master-tosfos')).fetch(new Request('https://internal/public'));
}
