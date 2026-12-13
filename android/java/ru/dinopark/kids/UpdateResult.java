package ru.dinopark.kids;
import android.content.*;
import android.content.pm.PackageInstaller;
import android.widget.Toast;

/** System confirmations only appear in response to a parent's explicit check. */
public final class UpdateResult extends BroadcastReceiver {
    @Override public void onReceive(Context context,Intent reply){
        int status=reply.getIntExtra(PackageInstaller.EXTRA_STATUS,PackageInstaller.STATUS_FAILURE);
        boolean manual=reply.getBooleanExtra("manual",false);
        if(status==PackageInstaller.STATUS_PENDING_USER_ACTION){
            Intent prompt=reply.getParcelableExtra(Intent.EXTRA_INTENT);
            if(manual&&prompt!=null){
                prompt.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                context.startActivity(prompt);
            }else{
                context.getSharedPreferences(Updates.PREF,0).edit().putBoolean("confirm",true).apply();
                try{context.getPackageManager().getPackageInstaller().abandonSession(
                    reply.getIntExtra(PackageInstaller.EXTRA_SESSION_ID,-1));}catch(Exception ignored){}
            }
        }else if(status!=PackageInstaller.STATUS_SUCCESS&&manual){
            Toast.makeText(context,reply.getBooleanExtra("en",false)?"Update not installed":"Обновление не установлено",Toast.LENGTH_LONG).show();
        }
    }
}
