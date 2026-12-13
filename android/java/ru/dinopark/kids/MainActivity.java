package ru.dinopark.kids;

import android.app.Activity;
import android.content.res.Configuration;
import android.graphics.Color;
import android.os.Build;
import android.os.Bundle;
import android.view.DisplayCutout;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.window.OnBackInvokedDispatcher;

import java.io.ByteArrayInputStream;

/** The game and all its sounds, fonts and art live in a single packaged document. */
public final class MainActivity extends Activity {
    private static final String PAGE = "file:///android_asset/index.html";
    private static final String PAUSE =
        "if(typeof window.dinoPause==='function')window.dinoPause();" +
        "document.querySelectorAll('audio,video').forEach(function(m){m.pause()});";

    private WebView game;
    private Updates updates;
    private boolean resumed;
    private boolean handlingBack;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        FrameLayout frame = new FrameLayout(this);
        frame.setBackgroundColor(Color.rgb(89, 200, 230));
        game = new WebView(this);
        game.setBackgroundColor(Color.rgb(101, 185, 209));
        frame.addView(game, new FrameLayout.LayoutParams(-1, -1));
        if (Build.VERSION.SDK_INT >= 28) {
            WindowManager.LayoutParams params = getWindow().getAttributes();
            params.layoutInDisplayCutoutMode =
                WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(params);
            frame.setOnApplyWindowInsetsListener((view, insets) -> {
                DisplayCutout cut = insets.getDisplayCutout();
                if (cut == null) view.setPadding(0, 0, 0, 0);
                else view.setPadding(cut.getSafeInsetLeft(), cut.getSafeInsetTop(),
                                     cut.getSafeInsetRight(), cut.getSafeInsetBottom());
                // The frame has already reserved space for the physical cutout.
                return insets.consumeDisplayCutout();
            });
        }
        setContentView(frame);
        immersiveMode();

        WebSettings settings = game.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setBlockNetworkLoads(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setAllowFileAccessFromFileURLs(false);
        settings.setAllowUniversalAccessFromFileURLs(false);
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setSupportZoom(false);
        game.setOverScrollMode(View.OVER_SCROLL_NEVER);
        game.setVerticalScrollBarEnabled(false);
        game.setHorizontalScrollBarEnabled(false);
        game.setOnLongClickListener(view -> true);
        updates = new Updates(this, game);
        game.addJavascriptInterface(updates, "DinoUpdates");
        game.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                return !PAGE.equals(req.getUrl().toString());
            }

            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
                String scheme = req.getUrl().getScheme();
                if (PAGE.equals(req.getUrl().toString()) || "data".equals(scheme)
                        || "blob".equals(scheme)) return null;
                return new WebResourceResponse("text/plain", "utf-8",
                                               new ByteArrayInputStream(new byte[0]));
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                if (PAGE.equals(url)) updates.refreshBadge();
                if (!resumed && PAGE.equals(url)) view.evaluateJavascript(PAUSE, null);
            }
        });
        if (Build.VERSION.SDK_INT >= 33)
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(
                OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::gameBack);
        game.loadUrl(PAGE);
        updates.checkOnLaunch();
    }

    private void immersiveMode() {
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            WindowInsetsController control = getWindow().getInsetsController();
            if (control != null) {
                control.setSystemBarsBehavior(
                    WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                control.hide(WindowInsets.Type.systemBars());
            }
        } else {
            getWindow().getDecorView().setSystemUiVisibility(
                View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN |
                View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN |
                View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_LAYOUT_STABLE);
        }
    }

    @Override
    public void onConfigurationChanged(Configuration config) {
        super.onConfigurationChanged(config);
        immersiveMode();
        getWindow().getDecorView().requestApplyInsets();
    }

    @Override
    public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (focus) immersiveMode();
    }

    @Override
    public void onBackPressed() {
        gameBack();
    }

    private void gameBack() {
        if (handlingBack || game == null) return;
        handlingBack = true;
        game.evaluateJavascript("typeof window.dinoBack==='function' && window.dinoBack()===true",
            handled -> {
                handlingBack = false;
                if (!"true".equals(handled) && !isFinishing() && !isDestroyed()) finish();
            });
    }

    @Override
    protected void onPause() {
        resumed = false;
        game.evaluateJavascript(PAUSE, null);
        game.onPause();
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        resumed = true;
        game.onResume();
        if (updates != null) updates.onResume();
        game.evaluateJavascript("if(typeof window.dinoResume==='function')window.dinoResume()", null);
        immersiveMode();
    }

    @Override
    protected void onDestroy() {
        ((FrameLayout) game.getParent()).removeView(game);
        updates.destroy();
        game.removeJavascriptInterface("DinoUpdates");
        game.destroy();
        game = null;
        super.onDestroy();
    }
}
