export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname.length > 1 && url.pathname.endsWith("/")) {
      const target = url.pathname.slice(0, -1).replace(/^[/\\]+/, "/");
      return new Response(null, {
        status: 308,
        headers: { Location: target + url.search },
      });
    }
    const asset = await env.ASSETS.fetch(request);
    if (asset.status !== 404) return asset;
    const notFoundUrl = new URL(request.url);
    notFoundUrl.pathname = "/404.html";
    notFoundUrl.search = "";
    const notFound = await env.ASSETS.fetch(notFoundUrl.toString());
    return new Response(notFound.body, {
      status: 404,
      headers: { "Content-Type": notFound.headers.get("Content-Type") ?? "text/html; charset=utf-8" },
    });
  },
};