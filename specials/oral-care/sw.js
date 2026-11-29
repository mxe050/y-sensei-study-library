if(!self.define){let e,i={};const s=(s,n)=>(s=new URL(s+".js",n).href,i[s]||new Promise(i=>{if("document"in self){const e=document.createElement("script");e.src=s,e.onload=i,document.head.appendChild(e)}else e=s,importScripts(s),i()}).then(()=>{let e=i[s];if(!e)throw new Error(`Module ${s} didn’t register its module`);return e}));self.define=(n,r)=>{const o=e||("document"in self?document.currentScript.src:"")||location.href;if(i[o])return;let t={};const l=e=>s(e,o),c={module:{uri:o},exports:t,require:l};i[o]=Promise.all(n.map(e=>c[e]||l(e))).then(e=>(r(...e),t))}}
define(['./workbox-8c29f6e4'], function(workbox) {
  'use strict';
  const scope = new URL(self.registration.scope);
  if (scope.pathname !== '/special/oral-care/') return;
  self.skipWaiting();
  workbox.clientsClaim();
  // Consult current publication first. Fall back to cached HTML only during a network outage.
  workbox.registerRoute(({request, url}) => request.mode === 'navigate' &&
    url.origin === scope.origin && [scope.pathname, scope.pathname + 'index.html'].includes(url.pathname),
    async context => {
      try {
        return await fetch(context.request, {cache: 'no-store'});
      } catch (error) {
        return workbox.createHandlerBoundToURL('index.html')(context);
      }
    });
  workbox.precacheAndRoute([
    {
        "url": "index.html",
        "revision": "b49182f0824b485584297752"
    },
    {
        "url": "registerSW.js",
        "revision": "8f9bb402f32051c8985a0fad"
    },
    {
        "url": "icons.svg",
        "revision": "b45fa506195cfcdef406ba9f"
    },
    {
        "url": "favicon.svg",
        "revision": "61bc9a161de58248288e6905"
    },
    {
        "url": "assets/index-8e1396f969e0.js",
        "revision": "8e1396f969e0df5801bcc5e5"
    },
    {
        "url": "assets/index-c16cb9d2045f.css",
        "revision": "c16cb9d2045f4b2f38c00216"
    },
    {
        "url": "manifest.webmanifest",
        "revision": "40bd82075834a8ad91ff04be"
    }
], {});
  workbox.cleanupOutdatedCaches();
  // MP4 requests go directly to the server so Range and 206 seeking are preserved.
});
