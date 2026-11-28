package cn.kaoqin.cloudmonitor;

import android.Manifest;
import android.app.Activity;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.graphics.Typeface;
import android.view.Gravity;
import android.widget.*;
import androidx.work.*;

import java.net.HttpURLConnection;
import java.net.URL;
import java.util.concurrent.TimeUnit;

public class MainActivity extends Activity {
    static final String PREF="monitor_events";
    TextView status, detail, history;
    @Override public void onCreate(Bundle b) {
        super.onCreate(b);
        createChannel();
        if (Build.VERSION.SDK_INT>=33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},10);
        LinearLayout root=new LinearLayout(this); root.setOrientation(1); root.setPadding(28,32,28,24);
        root.setBackgroundColor(0xfff5f7fa);
        TextView title=new TextView(this); title.setText("华为云备份监控"); title.setTextSize(25); title.setTypeface(null,Typeface.BOLD); title.setTextColor(0xff182230);
        root.addView(title);
        TextView sub=new TextView(this); sub.setText("考勤助手 · 服务器健康监测"); sub.setTextSize(13); sub.setTextColor(0xff667085); root.addView(sub);
        status=card(root,"服务器状态","正在检测…");
        detail=card(root,"检测详情","连接华为云 HTTPS 健康接口");
        Button refresh=new Button(this); refresh.setText("立即检测"); root.addView(refresh);
        TextView histTitle=new TextView(this); histTitle.setText("异常记录"); histTitle.setTextSize(19); histTitle.setTypeface(null,Typeface.BOLD); histTitle.setPadding(0,28,0,8); root.addView(histTitle);
        history=new TextView(this); history.setTextSize(13); history.setTextColor(0xff344054); root.addView(history);
        ScrollView scroll=new ScrollView(this); scroll.addView(root); setContentView(scroll);
        refresh.setOnClickListener(v->checkNow());
        WorkManager.getInstance(this).enqueueUniqueWork("cloud-monitor-first-check",ExistingWorkPolicy.REPLACE, new OneTimeWorkRequest.Builder(MonitorWorker.class).build());
        WorkManager.getInstance(this).enqueueUniquePeriodicWork("cloud-monitor",ExistingPeriodicWorkPolicy.UPDATE,
            new PeriodicWorkRequest.Builder(MonitorWorker.class,15,TimeUnit.MINUTES).build());
        showHistory(); checkNow();
    }
    TextView card(LinearLayout root,String label,String value) {
        TextView t=new TextView(this); t.setText(label+"\n"+value); t.setTextSize(17); t.setTextColor(0xff344054); t.setPadding(20,18,20,18);
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2); p.setMargins(0,18,0,0); t.setBackgroundColor(0xffffffff); root.addView(t,p); return t;
    }
    void createChannel() {
        if(Build.VERSION.SDK_INT>=26) { NotificationChannel c=new NotificationChannel("cloud_alerts","云服务异常提醒",NotificationManager.IMPORTANCE_HIGH); c.setDescription("服务器离线和恢复通知"); getSystemService(NotificationManager.class).createNotificationChannel(c); }
    }
    void checkNow() {
        status.setText("服务器状态\n正在检测…");
        new Thread(()->{
            String result; int code=-1;
            try { HttpURLConnection c=(HttpURLConnection)new URL("https://121.37.133.217/health").openConnection(); c.setConnectTimeout(8000); c.setReadTimeout(8000); c.setRequestMethod("GET"); code=c.getResponseCode(); result=code==200?"在线":"HTTP "+code; c.disconnect(); }
            catch(Exception e){ result="连接失败："+e.getClass().getSimpleName(); }
            final String r=result; final int h=code;
            runOnUiThread(()->{ status.setText("服务器状态\n"+(h==200?"● 在线":"● 异常")); detail.setText("检测详情\n"+r+"\n接口：https://121.37.133.217/health"); });
        }).start();
    }
    @Override protected void onResume(){ super.onResume(); if(history!=null) showHistory(); }
    void showHistory(){ history.setText(getSharedPreferences(PREF,0).getString("history","暂无异常记录")); }
}
