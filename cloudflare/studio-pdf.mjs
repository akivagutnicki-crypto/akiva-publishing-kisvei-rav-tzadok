// Private, transient PDF rendering. Manuscript HTML is never stored or logged.
export class PdfError extends Error {
  constructor(message, status = 400, code = 'invalid_pdf') { super(message); this.status = status; this.code = code; }
}
const check = (condition, message, status, code) => { if (!condition) throw new PdfError(message, status, code); };
export async function renderStudioPdf(body, env) {
  check(env.STUDIO_PDF_BROWSER?.quickAction && env.STUDIO_PDF_RATE_LIMITER?.limit, 'PDF download is not available yet. Use Print / Save as PDF for now.', 503, 'pdf_unavailable');
  check(body && Object.keys(body).every(k => ['html', 'fileName', 'pageCount'].includes(k)), 'Invalid PDF request.');
  check(typeof body.html === 'string' && body.html.length > 50 && body.html.length <= 16000000, 'The PDF proof is too large. Export a shorter page range.', 413, 'pdf_too_large');
  check(Number.isSafeInteger(body.pageCount) && body.pageCount >= 1 && body.pageCount <= 1200, 'Choose between 1 and 1,200 pages.');
  check(typeof body.fileName === 'string' && /^[A-Za-z0-9 _-]{1,140}\.pdf$/.test(body.fileName), 'Invalid PDF file name.');
  check(!/<\s*(?:script|iframe|frame|object|embed|base|link)\b/i.test(body.html), 'The proof contains unsupported active content.');
  // Block scripts and all outbound requests, even in adversarial HTML or CSS.
  // Fonts and illustrations must be self-contained data URLs.
  const policy = "default-src 'none'; script-src 'none'; style-src 'unsafe-inline'; font-src data:; img-src data:; connect-src 'none'; frame-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'";
  let html = body.html.replace(/<meta\b[^>]*>/gi, '').replace(/<\/?a\b[^>]*>/gi, '');
  check(/<head\b[^>]*>/i.test(html), 'The proof is missing its page styles.');
  html = html.replace(/<head\b[^>]*>/i, tag => tag + '<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="' + policy + '">');
  let allowance;
  try { allowance = await env.STUDIO_PDF_RATE_LIMITER.limit({key:'studio-pdf-global'}); } catch { throw new PdfError('PDF download is temporarily unavailable.',503,'pdf_unavailable'); }
  check(allowance?.success === true, 'Please wait a minute before downloading another PDF.', 429, 'pdf_rate_limited');
  let response;
  try {
    response = await env.STUDIO_PDF_BROWSER.quickAction('pdf', {
      html,
      gotoOptions: {waitUntil:'networkidle0', timeout:45000},
      rejectRequestPattern: ['.*'],
      pdfOptions: {preferCSSPageSize:true, printBackground:true, displayHeaderFooter:false, scale:1, margin:{top:'0',bottom:'0',left:'0',right:'0'}, timeout:45000},
    });
  } catch { throw new PdfError('The PDF could not be generated. Try a shorter page range or use Print / Save as PDF.',502,'pdf_render_failed'); }
  check(response?.ok && /application\/pdf/i.test(response.headers.get('content-type') || ''), 'The PDF service did not return a finished PDF. Try again shortly.', 502, 'pdf_render_failed');
  return new Response(response.body, {headers:{
    'content-type':'application/pdf',
    'content-disposition':'attachment; filename="' + body.fileName + '"',
    'cache-control':'no-store',
    'x-content-type-options':'nosniff',
  }});
}
