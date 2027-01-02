# Additional frontend license sources

Vite's license report covers package modules in the Rollup bundle, but does
not necessarily cover CSS-only dependencies, static fonts, generated legacy
polyfills or code already bundled by dependencies. The supplemental report
collects those known notices. It is intentionally conservative and does not
assert that all transitive dependencies are linked or served to the browser.

- `Roboto-2-Apache-2.0.txt`: [Roboto 2](https://github.com/googlefonts/roboto-2/blob/main/LICENSE).
  The normal and medium WOFF2 name records identify Roboto 2.001101 and
  2.001152 (2014), respectively, with the Apache-2.0 license URL.
- `Roboto-3-OFL-1.1.txt`: [Google Fonts Roboto 3, 2020](https://github.com/google/fonts/blob/113bac0943d5b85dcc6c2c01b48fae88d4b5c52a/ofl/roboto/OFL.txt).
  The bold WOFF2 files have font revision 3.004 and are unchanged from
  [File Browser's 2021 commit](https://github.com/filebrowser/filebrowser/commit/98d79b8ed955df5691a306d709b4ab60d91da408).
  Roboto 3 at that time was distributed under OFL-1.1; the Roboto 2 files
  retain their separate Apache-2.0 terms.
- `vue-devtools-api-6.6.4.txt`: [Vue Devtools v6.6.4 license](https://github.com/vuejs/devtools-v6/blob/v6.6.4/LICENSE)
  omitted from the npm package.
- `node-7.0.0.txt`: first-party license terms from [Node.js 7.0.0](https://github.com/nodejs/node/blob/v7.0.0/LICENSE),
  for the POSIX path routines copied into path-webpack 0.0.3; unrelated Node.js
  external libraries are not part of this notice.
- `videojs-http-streaming-3.17.3.txt`: [Video.js HTTP streaming 3.17.3 license](https://github.com/videojs/http-streaming/blob/v3.17.3/LICENSE).
  The `video.js` 8.23.7 distribution includes this exact version, including
  the BSD notice for the Stanford Javascript Cryptography Library adaptation.

The package source for marks-pane 1.0.9 declares MIT and names Fred Chasen
as the author, but includes no separate copyright or license file. The report
records that declaration/attribution and the standard MIT terms without
inventing the missing copyright notice. This upstream omission should be
rechecked if the package changes.
