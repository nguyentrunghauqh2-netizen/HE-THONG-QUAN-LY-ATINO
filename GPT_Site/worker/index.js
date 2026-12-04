function unavailable(request, message) {
  const api = new URL(request.url).pathname.startsWith('/online-api/') ||
    new URL(request.url).pathname.startsWith('/api/');
  return new Response(api ? JSON.stringify({error:message}) :
    '<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>ATINO</title><body style="font:16px/1.6 system-ui;max-width:560px;margin:12vh auto;padding:24px"><h1>ATINO</h1><p>'+message+'</p><button onclick="location.reload()">Thử lại</button></body></html>', {
      status:503,
      headers:{'Content-Type':api?'application/json; charset=utf-8':'text/html; charset=utf-8','Cache-Control':'no-store'}
    });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const allowed = url.pathname === '/' || url.pathname === '/favicon.ico' ||
      url.pathname.startsWith('/assets/') || url.pathname.startsWith('/online-api/') ||
      url.pathname.startsWith('/api/');
    if (!allowed) return new Response('Không tìm thấy trang.',{status:404});
    if (!['GET','HEAD','POST','PUT','PATCH','DELETE','OPTIONS'].includes(request.method)) {
      return new Response('Phương thức không được hỗ trợ.',{status:405});
    }
    if (!['GET','HEAD','OPTIONS'].includes(request.method)) {
      const origin = request.headers.get('Origin');
      if (origin && origin !== url.origin) {
        return new Response(JSON.stringify({error:'Nguồn yêu cầu không hợp lệ.'}),{
          status:403,headers:{'Content-Type':'application/json','Cache-Control':'no-store'}
        });
      }
    }
    if (!env.ATINO_API_ORIGIN) return unavailable(request,'Chưa cấu hình kết nối đến máy chủ cửa hàng.');
    const upstream = new URL(env.ATINO_API_ORIGIN);
    if (upstream.protocol !== 'https:' || !upstream.hostname.endsWith('.trycloudflare.com')) {
      return unavailable(request,'Địa chỉ kết nối cửa hàng cần được kiểm tra lại.');
    }
    const destination = new URL(url.pathname + url.search, upstream);
    const headers = new Headers(request.headers);
    headers.delete('Host');
    headers.delete('Content-Length');
    headers.delete('OAI-Sites-Authorization');
    headers.set('X-Forwarded-Proto','https');
    try {
      const response = await fetch(destination, {
        method:request.method,headers,redirect:'manual',
        body:['GET','HEAD'].includes(request.method)?undefined:request.body,
        signal:AbortSignal.timeout(25000)
      });
      if (response.status >= 500) {
        return unavailable(request,'Máy chủ cửa hàng tạm mất kết nối. Hãy kiểm tra máy chạy ATINO và đường kết nối tạm.');
      }
      const outgoing = new Headers(response.headers);
      outgoing.set('Cache-Control','no-store');
      const cookie = outgoing.get('Set-Cookie');
      if (cookie) outgoing.set('Set-Cookie',cookie.replace(/;\s*Domain=[^;]+/ig,'')+
        (/;\s*Secure(?:;|$)/i.test(cookie)?'':'; Secure'));
      const location = outgoing.get('Location');
      if (location?.startsWith(upstream.origin)) {
        outgoing.set('Location',url.origin+location.slice(upstream.origin.length));
      }
      outgoing.set('X-Content-Type-Options','nosniff');
      return new Response(response.body,{status:response.status,statusText:response.statusText,headers:outgoing});
    } catch {
      return unavailable(request,'Máy chủ cửa hàng tạm mất kết nối. Máy chạy SQL Server và kết nối tạm cần được bật.');
    }
  }
};
