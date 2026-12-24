package com.taxora.web;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.ParcelFileDescriptor;
import android.print.PageRange;
import android.print.PrintAttributes;
import android.print.PrintDocumentAdapter;
import android.print.PrintDocumentInfo;
import android.print.PrintManager;
import android.util.Base64;
import android.view.WindowInsets;
import android.webkit.JavascriptInterface;
import android.webkit.JsResult;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;

import java.io.ByteArrayInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.util.HashMap;
import java.util.Map;

/** Shows the bundled web build. Every request is answered from the APK; nothing else is loaded. */
public class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private static final String CSP = "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'; "
            + "connect-src 'self'; style-src 'self'; img-src 'self' data:; manifest-src 'self'; base-uri 'none'; "
            + "form-action 'none'; object-src 'none'";
    private static final int PICK = 1;
    private static final int SAVE = 2;

    private WebView web;
    private ValueCallback<Uri[]> picking;
    private byte[] saving;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        FrameLayout root = new FrameLayout(this);
        root.addView(web);
        // Keep the page clear of the status bar, camera cutout, navigation bar and keyboard (Android 15 draws edge to edge).
        root.setOnApplyWindowInsetsListener((view, insets) -> {
            if (android.os.Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets bars = insets.getInsets(WindowInsets.Type.systemBars()
                        | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                view.setPadding(bars.left, bars.top, bars.right, bars.bottom);
                return WindowInsets.CONSUMED;
            }
            return view.onApplyWindowInsets(insets);
        });
        setContentView(root);

        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        web.addJavascriptInterface(new Bridge(), "TaxoraAndroid");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                return asset(request.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return !HOST.equals(request.getUrl().getHost());   // links elsewhere are not followed
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            /** The page's own question, without the "The page at https://..." heading WebView would add. */
            @Override
            public boolean onJsConfirm(WebView view, String url, String message, JsResult answer) {
                new AlertDialog.Builder(MainActivity.this).setMessage(message)
                        .setPositiveButton(android.R.string.ok, (dialog, which) -> answer.confirm())
                        .setNegativeButton(android.R.string.cancel, (dialog, which) -> answer.cancel())
                        .setOnCancelListener(dialog -> answer.cancel()).show();
                return true;
            }

            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (picking != null) picking.onReceiveValue(null);
                picking = callback;
                Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
                try {
                    startActivityForResult(intent, PICK);
                } catch (ActivityNotFoundException e) {
                    picking = null;
                    return false;
                }
                return true;
            }
        });
        web.loadUrl("https://" + HOST + "/index.html");
    }

    /** The file from the APK's assets, or 404. Never returns null, so nothing falls through to the network. */
    private WebResourceResponse asset(Uri url) {
        String path = url.getPath() == null ? "" : url.getPath().substring(1);
        if (path.isEmpty()) path = "index.html";
        Map<String, String> headers = new HashMap<>();
        headers.put("Content-Security-Policy", CSP);
        headers.put("X-Content-Type-Options", "nosniff");
        if (HOST.equals(url.getHost()) && !path.contains("..")) {
            try {
                return new WebResourceResponse(mime(path), null, 200, "OK", headers, getAssets().open(path));
            } catch (IOException missing) {
                // fall through to 404
            }
        }
        return new WebResourceResponse("text/plain", "utf-8", 404, "Not found", headers, new ByteArrayInputStream(new byte[0]));
    }

    private static String mime(String path) {
        if (path.endsWith(".html")) return "text/html";
        if (path.endsWith(".js") || path.endsWith(".mjs")) return "text/javascript";
        if (path.endsWith(".css")) return "text/css";
        if (path.endsWith(".json")) return "application/json";
        if (path.endsWith(".wasm")) return "application/wasm";
        if (path.endsWith(".svg")) return "image/svg+xml";
        if (path.endsWith(".webmanifest")) return "application/manifest+json";
        if (path.endsWith(".pdf")) return "application/pdf";
        return "application/octet-stream";
    }

    /** What the page cannot do in a WebView: save a file where the user chooses, and print a PDF. */
    private final class Bridge {
        @JavascriptInterface
        public void saveFile(String name, String type, String base64) {
            byte[] data = Base64.decode(base64, Base64.DEFAULT);
            runOnUiThread(() -> {
                saving = data;
                Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                        .setType(type).putExtra(Intent.EXTRA_TITLE, name);
                try {
                    startActivityForResult(intent, SAVE);
                } catch (ActivityNotFoundException e) {
                    say("No app on this device can save files.");
                }
            });
        }

        @JavascriptInterface
        public void printPdf(String name, String base64) {
            byte[] data = Base64.decode(base64, Base64.DEFAULT);
            runOnUiThread(() -> ((PrintManager) getSystemService(Context.PRINT_SERVICE))
                    .print(name, new PdfPages(name, data), null));
        }
    }

    private static final class PdfPages extends PrintDocumentAdapter {
        private final String name;
        private final byte[] data;

        PdfPages(String name, byte[] data) {
            this.name = name;
            this.data = data;
        }

        @Override
        public void onLayout(PrintAttributes before, PrintAttributes after, CancellationSignal cancel,
                             LayoutResultCallback callback, Bundle extras) {
            if (cancel.isCanceled()) {
                callback.onLayoutCancelled();
                return;
            }
            callback.onLayoutFinished(new PrintDocumentInfo.Builder(name)
                    .setContentType(PrintDocumentInfo.CONTENT_TYPE_DOCUMENT).build(), true);
        }

        @Override
        public void onWrite(PageRange[] pages, ParcelFileDescriptor destination, CancellationSignal cancel,
                            WriteResultCallback callback) {
            try (OutputStream out = new FileOutputStream(destination.getFileDescriptor())) {
                out.write(data);
                callback.onWriteFinished(new PageRange[]{PageRange.ALL_PAGES});
            } catch (IOException e) {
                callback.onWriteFailed(e.getMessage());
            }
        }
    }

    /** Back goes to the previous screen of the app, and leaves only from the first one. */
    @Override
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        Uri uri = result == RESULT_OK && data != null ? data.getData() : null;
        if (request == PICK && picking != null) {
            picking.onReceiveValue(uri == null ? null : new Uri[]{uri});
            picking = null;
        } else if (request == SAVE) {
            byte[] bytes = saving;
            saving = null;
            if (uri == null) return;
            if (bytes == null) {
                say("The file was not saved. Try again.");
                return;
            }
            try (OutputStream out = getContentResolver().openOutputStream(uri, "wt")) {
                out.write(bytes);
                say("Saved.");
            } catch (IOException | NullPointerException e) {
                say("The file was not saved: " + e.getMessage());
            }
        }
    }

    private void say(String text) {
        Toast.makeText(this, text, Toast.LENGTH_LONG).show();
    }
}
