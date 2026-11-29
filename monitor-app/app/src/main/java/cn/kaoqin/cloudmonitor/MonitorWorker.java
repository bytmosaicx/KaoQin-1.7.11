package cn.kaoqin.cloudmonitor;

import android.app.Notification;
import android.app.NotificationManager;
import android.content.Context;
import android.os.Build;
import androidx.core.app.NotificationCompat;
import androidx.work.Worker;
import androidx.work.WorkerParameters;
import java.net.HttpURLConnection;
import java.net.URL;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;

public class MonitorWorker extends Worker {
    public MonitorWorker(Context c, WorkerParameters p){super(c,p);}
    @Override public Result doWork(){
        Context c=getApplicationContext(); boolean online=false; String reason="未知错误";
        try { HttpURLConnection x=(HttpURLConnection)new URL("https://121.37.133.217/health").openConnection(); x.setConnectTimeout(8000); x.setReadTimeout(8000); x.setRequestMethod("GET"); online=x.getResponseCode()==200; reason="HTTP "+x.getResponseCode(); x.disconnect(); }
        catch(Exception e){reason=e.getClass().getSimpleName();}
        // Sample NIC counters during background checks so observed usage continues when the app is closed.
        try {
            HttpURLConnection t=(HttpURLConnection)new URL("https://121.37.133.217/monitor/traffic").openConnection();
            t.setConnectTimeout(8000); t.setReadTimeout(8000);
            t.setRequestProperty("X-Monitor-Token","kqm_7c91e5a2b8d34f60_monitor_readonly_2026");
            t.getResponseCode(); t.disconnect();
        } catch(Exception ignored) { }
        String old=c.getSharedPreferences(MainActivity.PREF,0).getString("last_state","unknown");
        String now=online?"online":"offline";
        if(!now.equals(old)){
            String time=new SimpleDateFormat("yyyy-MM-dd HH:mm:ss",Locale.getDefault()).format(new Date());
            String event=time+"  "+(online?"服务器恢复正常":"服务器异常")+"（"+reason+"）\n";
            String previous=c.getSharedPreferences(MainActivity.PREF,0).getString("history","");
            c.getSharedPreferences(MainActivity.PREF,0).edit().putString("history",(event+previous).substring(0,Math.min(2500,(event+previous).length()))).putString("last_state",now).apply();
            if(!"unknown".equals(old) || !online) {
                Notification n=new NotificationCompat.Builder(c,"cloud_alerts").setSmallIcon(android.R.drawable.stat_notify_error)
                    .setContentTitle(online?"云备份服务器已恢复":"云备份服务器异常").setContentText(online?"服务器健康接口已恢复响应":reason)
                    .setPriority(NotificationCompat.PRIORITY_HIGH).setAutoCancel(true).build();
                ((NotificationManager)c.getSystemService(Context.NOTIFICATION_SERVICE)).notify(1001,n);
            }
        }
        return Result.success();
    }
}
