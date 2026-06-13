/*
 * Universal Android SSL unpinning for traffic inspection.
 *
 * Hooks the common pinning surfaces so the Mindbody app will accept the
 * mitmproxy CA you installed on the emulator, letting you read its API calls.
 * This is for inspecting traffic from an app on YOUR OWN device/account.
 *
 * Usage (see /frida/run-capture.sh):
 *   frida -U -l frida/ssl-unpinning.js -f <package> --no-pause
 */
'use strict';

Java.perform(function () {
  console.log('[*] SSL unpinning loaded');

  // 1) OkHttp3 CertificatePinner.check() -> no-op (most mobile apps, incl. RN/OkHttp)
  try {
    var CertificatePinner = Java.use('okhttp3.CertificatePinner');
    var checkOverloads = CertificatePinner.check.overloads;
    checkOverloads.forEach(function (ov) {
      ov.implementation = function () {
        console.log('[+] OkHttp CertificatePinner.check bypassed: ' + (arguments.length ? arguments[0] : ''));
        return;
      };
    });
  } catch (e) { /* not present */ }

  // 2) Default X509TrustManager -> trust everything
  try {
    var X509TrustManager = Java.use('javax.net.ssl.X509TrustManager');
    var SSLContext = Java.use('javax.net.ssl.SSLContext');
    var TrustManager = Java.registerClass({
      name: 'dev.local.TrustAll',
      implements: [X509TrustManager],
      methods: {
        checkClientTrusted: function () {},
        checkServerTrusted: function () {},
        getAcceptedIssuers: function () { return []; },
      },
    });
    var initOv = SSLContext.init.overload(
      '[Ljavax.net.ssl.KeyManager;', '[Ljavax.net.ssl.TrustManager;', 'java.security.SecureRandom');
    initOv.implementation = function (km, tm, sr) {
      console.log('[+] SSLContext.init -> injecting permissive TrustManager');
      initOv.call(this, km, [TrustManager.$new()], sr);
    };
  } catch (e) { /* ignore */ }

  // 3) Conscrypt / TrustManagerImpl.verifyChain (Android platform pinning)
  try {
    var TMImpl = Java.use('com.android.org.conscrypt.TrustManagerImpl');
    TMImpl.verifyChain.implementation = function (untrusted, trustAnchor, host, clientAuth, ocsp, tlsSct) {
      console.log('[+] TrustManagerImpl.verifyChain bypassed for ' + host);
      return untrusted;
    };
  } catch (e) { /* ignore */ }

  console.log('[*] Hooks installed — point the device proxy at mitmproxy and book a class.');
});
