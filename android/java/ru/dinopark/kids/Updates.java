package ru.dinopark.kids;

import android.app.AlertDialog;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageInstaller;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.net.ConnectivityManager;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;
import android.webkit.JavascriptInterface;
import android.webkit.WebView;
import android.widget.Toast;
import android.widget.Button;
import java.io.*;
import java.net.URL;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.Locale;
import java.util.concurrent.Executors;
import java.util.concurrent.ExecutorService;
import javax.net.ssl.HttpsURLConnection;
import org.json.JSONArray;
import org.json.JSONObject;

/** The WebView has no network access. This updater accepts no external URL or filename. */
public final class Updates {
    static final String PREF = "github-release";
    private static final String REPO = "dum313/dinopark";
    private static final String API = "https://api.github.com/repos/"+REPO+"/releases/latest";
    private static final int MAX = 160*1024*1024;
    private static final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final MainActivity activity;
    private final WebView view;
    private final SharedPreferences prefs;
    private volatile boolean closed, english, busy;
    private boolean asked;
    private static final int SIGNATURES = Build.VERSION.SDK_INT >= 28
        ? PackageManager.GET_SIGNING_CERTIFICATES : PackageManager.GET_SIGNATURES;

    Updates(MainActivity a, WebView web) {
        activity=a; view=web; prefs=a.getSharedPreferences(PREF, Context.MODE_PRIVATE);
        english=!"ru".equals(Locale.getDefault().getLanguage());
    }
    private String tr(String ru,String en){return english?en:ru;}
    private PackageInfo local() throws Exception {
        return activity.getPackageManager().getPackageInfo(activity.getPackageName(),SIGNATURES);
    }
    private static long number(PackageInfo info){
        return Build.VERSION.SDK_INT>=28?info.getLongVersionCode():info.versionCode;
    }
    private static Signature[] keys(PackageInfo info){
        return Build.VERSION.SDK_INT>=28?info.signingInfo.getApkContentsSigners():info.signatures;
    }
    private boolean permission(){
        return Build.VERSION.SDK_INT<26 || activity.getPackageManager().canRequestPackageInstalls();
    }
    public void destroy(){closed=true;}
    public void onResume(){
        if(asked){asked=false;if(permission())check(true);}
    }
    void checkOnLaunch(){
        try {
            if(prefs.getLong("target",0)<=number(local())){
                prefs.edit().remove("target").remove("confirm").apply();
                new File(activity.getCacheDir(),"park-update.apk").delete();
            }
        } catch(Exception ignored) {}
        long age=System.currentTimeMillis()-prefs.getLong("checked",0);
        if(prefs.getBoolean("automatic",true) && (age<0||age>=86400000L))check(false);
    }
    void refreshBadge(){
        if(!closed)activity.runOnUiThread(()->{
            if(!closed)view.evaluateJavascript("document.documentElement.dataset.update='"+
                    (prefs.getLong("target",0)>0?"yes":"no")+"'",null);
        });
    }
    private void note(String ru,String en){
        activity.runOnUiThread(()->{if(!closed)Toast.makeText(activity,tr(ru,en),Toast.LENGTH_LONG).show();});
    }
    @JavascriptInterface public void settings(boolean en){
        english=en;
        activity.runOnUiThread(()->{
            if(closed||activity.isFinishing())return;
            boolean auto=prefs.getBoolean("automatic",true);
            String current="";
            try{current=local().versionName;}catch(Exception ignored){}
            String message=tr("При запуске игра проверяет GitHub раз в сутки. Автозагрузка только в безлимитной сети. Android может запросить разрешение на установку. Ручная проверка использует текущую сеть.",
                "The game checks GitHub once a day on launch. Automatic downloads use unmetered networks only. Android may ask for installation permission. A manual check uses the current connection.");
            if(prefs.getLong("target",0)>0)message=tr("Есть новая версия.\n\n","An update is available.\n\n")+message;
            AlertDialog.Builder menu = new AlertDialog.Builder(activity);
            if (!permission()) {
                Button grant = new Button(activity);
                grant.setText(tr("Разрешить установку из ДиноПарка","Allow DinoPark to install updates"));
                menu.setView(grant);
                grant.setOnClickListener(v -> {
                    try {
                        activity.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                                Uri.parse("package:"+activity.getPackageName())));
                    } catch(Exception e) {
                        note("Откройте настройки приложений Android.","Open Android app settings.");
                    }
                });
            }
            menu.setTitle(tr("Обновления · ","Updates · ")+current)
                .setMessage(message+"\n\n"+tr("Автообновление ","Auto-update ")+(auto?tr("включено","on"):tr("выключено","off")))
                .setNeutralButton(auto?tr("Выключить","Turn off"):tr("Включить","Turn on"),(d,w)->{
                    prefs.edit().putBoolean("automatic",!auto).apply();
                    if(!auto)check(false);
                })
                .setNegativeButton(tr("Закрыть","Close"),null)
                .setPositiveButton(tr("Проверить","Check now"),(d,w)->check(true)).show();
        });
    }

    private static HttpsURLConnection connect(String path) throws Exception{
        URL url=new URL(path);
        for(int i=0;i<5;i++){
            String h=url.getHost();
            if(!url.getProtocol().equals("https") || (url.getPort()!=-1 && url.getPort()!=443)
                || url.getUserInfo()!=null || !(h.equals("api.github.com") || h.equals("github.com")
                || h.equals("release-assets.githubusercontent.com") || h.equals("objects.githubusercontent.com")
                || h.equals("github-releases.githubusercontent.com")))throw new IOException("Unexpected release host");
            HttpsURLConnection con=(HttpsURLConnection)url.openConnection();
            con.setInstanceFollowRedirects(false);con.setConnectTimeout(12000);con.setReadTimeout(30000);
            con.setRequestProperty("User-Agent","DinoPark-Android-Updater");
            con.setRequestProperty("Accept-Encoding","identity");
            int code=con.getResponseCode();
            if(code==200)return con;
            String next=con.getHeaderField("Location");con.disconnect();
            if(code<300||code>=400||next==null)throw new IOException("Release unavailable");
            url=new URL(url,next);
        }
        throw new IOException("Redirect limit");
    }
    private JSONObject latest() throws Exception{
        HttpsURLConnection c=connect(API);
        try(InputStream in=c.getInputStream();ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] buf=new byte[8192];int n;
            while((n=in.read(buf))>0){
                if(out.size()+n>1048576)throw new IOException("Oversize metadata");
                out.write(buf,0,n);
            }
            return new JSONObject(out.toString("UTF-8"));
        }finally{c.disconnect();}
    }
    private static String download(String url,File file,long size) throws Exception{
        HttpsURLConnection c=connect(url);
        try(InputStream in=c.getInputStream();OutputStream out=new FileOutputStream(file)){
            MessageDigest sha=MessageDigest.getInstance("SHA-256");
            byte[] bytes=new byte[65536];long read=0;int n;
            while((n=in.read(bytes))>0){
                read+=n;if(read>size)throw new IOException("Oversize");
                sha.update(bytes,0,n);out.write(bytes,0,n);
            }
            if(read!=size)throw new IOException("Truncated file");
            StringBuilder hex=new StringBuilder("sha256:");
            for(byte b:sha.digest())hex.append(String.format(Locale.ROOT,"%02x",b&255));
            return hex.toString();
        }finally{c.disconnect();}
    }
    private void confirm(){
        activity.runOnUiThread(()->{
            if(closed||activity.isFinishing())return;
            new AlertDialog.Builder(activity)
                .setTitle(tr("Установить обновление?","Install update?"))
                .setMessage(tr("Версия с GitHub. Android откроет системное окно.","Update from GitHub. Android will open a system prompt."))
                .setNegativeButton(tr("Отмена","Cancel"),null)
                .setPositiveButton(tr("Продолжить","Continue"),(d,w)->{
                    if(!permission()){
                        asked=true;
                        try{activity.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                            Uri.parse("package:"+activity.getPackageName())));}
                        catch(Exception e){asked=false;note("Проверьте разрешения в настройках Android.","Check the app's installation permission in Android settings.");}
                    }else check(true);
                }).show();
        });
    }
    private void check(boolean manual){
        if(busy){if(manual)note("Уже проверяю…","Already checking…");return;}
        busy=true;
        if(manual)note("Проверяю GitHub…","Checking GitHub…");
        worker.execute(()->{
            File apk=new File(activity.getCacheDir(),"park-update.apk");
            try{
                PackageInfo mine=local();JSONObject r=latest();
                if(r.optBoolean("draft")||r.optBoolean("prerelease"))return;
                String tag=r.getString("tag_name");
                if(!tag.matches("v[0-9]+([.][0-9]+){1,3}"))throw new IOException("Invalid tag");
                JSONArray assets=r.getJSONArray("assets");JSONObject item=null;
                for(int i=0;i<assets.length();i++){
                    JSONObject a=assets.getJSONObject(i);
                    if("DinoPark.apk".equals(a.optString("name")))item=a;
                }
                if(item==null)throw new IOException("No APK");
                String label=item.getString("label");
                if(!label.matches("versionCode=[0-9]{1,9}"))throw new IOException("No version code");
                int code=Integer.parseInt(label.substring(12));
                if(code<=number(mine)){
                    prefs.edit().remove("target").putLong("checked",System.currentTimeMillis()).apply();
                    if(manual)note("У вас последняя версия.","You have the latest version.");
                    return;
                }
                prefs.edit().putLong("target",code).apply();refreshBadge();
                if(closed)return;
                if(!manual){
                    prefs.edit().putLong("checked",System.currentTimeMillis()).apply();
                    ConnectivityManager cm=(ConnectivityManager)activity.getSystemService(Context.CONNECTIVITY_SERVICE);
                    if(cm==null||cm.isActiveNetworkMetered()||!permission()||Build.VERSION.SDK_INT<31||
                            prefs.getBoolean("confirm",false)||!prefs.getBoolean("automatic",true))return;
                }else if(!permission()){confirm();return;}
                long size=item.getLong("size");
                String digest=item.getString("digest");
                if(size<=0||size>MAX||!digest.matches("sha256:[0-9a-f]{64}"))throw new IOException("Invalid asset");
                String source="https://github.com/"+REPO+"/releases/download/"+tag+"/DinoPark.apk";
                if(!source.equals(item.getString("browser_download_url")))throw new IOException("Invalid source");
                if(manual)note("Скачиваю обновление…","Downloading update…");
                if(!digest.equals(download(source,apk,size)))throw new IOException("Hash mismatch");
                PackageInfo next=activity.getPackageManager().getPackageArchiveInfo(apk.getAbsolutePath(),SIGNATURES);
                if(next==null||!mine.packageName.equals(next.packageName)||number(next)!=code||
                   !("v"+next.versionName).equals(tag)||keys(mine).length!=1||
                   !Arrays.equals(keys(mine),keys(next)))throw new IOException("Signature or version mismatch");
                if(closed||(!manual&&!prefs.getBoolean("automatic",true)))return;
                install(apk,manual);
                prefs.edit().putLong("checked",System.currentTimeMillis()).apply();
            }catch(Exception err){
                if(manual)note("Обновление недоступно. Проверьте сеть или попробуйте позже.","Update unavailable. Check your connection or try again later.");
            }finally{apk.delete();busy=false;refreshBadge();}
        });
    }
    private void install(File file,boolean manual) throws Exception{
        PackageInstaller pi=activity.getPackageManager().getPackageInstaller();
        PackageInstaller.SessionParams config=new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        config.setAppPackageName(activity.getPackageName());config.setSize(file.length());
        if(Build.VERSION.SDK_INT>=31)config.setRequireUserAction(manual?
                PackageInstaller.SessionParams.USER_ACTION_REQUIRED:PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED);
        int id=pi.createSession(config);
        try(PackageInstaller.Session session=pi.openSession(id)){
            try(InputStream src=new FileInputStream(file);OutputStream sink=session.openWrite("base.apk",0,file.length())){
                byte[] buf=new byte[65536];int n;
                while((n=src.read(buf))>0) sink.write(buf,0,n);
                session.fsync(sink);
            }
            Intent reply=new Intent(activity,UpdateResult.class).putExtra("manual",manual).putExtra("en",english);
            int flags=PendingIntent.FLAG_UPDATE_CURRENT|(Build.VERSION.SDK_INT>=31?PendingIntent.FLAG_MUTABLE:0);
            session.commit(PendingIntent.getBroadcast(activity,id,reply,flags).getIntentSender());
        }catch(Exception e){pi.abandonSession(id);throw e;}
    }
}
