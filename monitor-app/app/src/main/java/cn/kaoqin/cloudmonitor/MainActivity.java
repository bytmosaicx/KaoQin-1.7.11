package cn.kaoqin.cloudmonitor;

import android.Manifest;
import android.app.Activity;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.graphics.Typeface;
import android.view.View;
import android.widget.*;
import androidx.work.*;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.TimeUnit;

public class MainActivity extends Activity {
    static final String PREF="monitor_events";
    TextView status, detail, history, backups;
    EditText codeInput;
    @Override public void onCreate(Bundle b) {
        super.onCreate(b); createChannel();
        if (Build.VERSION.SDK_INT>=33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},10);
        LinearLayout root=new LinearLayout(this); root.setOrientation(1); root.setPadding(24,28,24,24); root.setBackgroundColor(0xfff5f7fa);
        TextView title=new TextView(this); title.setText("华为云备份监控"); title.setTextSize(25); title.setTypeface(null,Typeface.BOLD); title.setTextColor(0xff182230); root.addView(title);
        TextView sub=new TextView(this); sub.setText("考勤助手 · 服务器与云备份监测"); sub.setTextSize(14); sub.setTextColor(0xff667085); root.addView(sub);
        status=card(root,"服务器状态","正在检测…");
        detail=card(root,"检测详情","连接华为云 HTTPS 健康接口");
        TextView codeTitle=new TextView(this); codeTitle.setText("备份识别码"); codeTitle.setTextSize(18); codeTitle.setTypeface(null,Typeface.BOLD); codeTitle.setPadding(0,22,0,8); root.addView(codeTitle);
        codeInput=new EditText(this); codeInput.setSingleLine(true); codeInput.setHint("输入考勤助手云备份识别码"); codeInput.setText(getPreferences(0).getString("backup_code","")); root.addView(codeInput);
        TextView tip=new TextView(this); tip.setText("只查询此识别码对应的备份名称和时间，不读取备份内容。"); tip.setTextSize(12); tip.setTextColor(0xff667085); root.addView(tip);
        Button query=new Button(this); query.setText("保存识别码并查询备份"); root.addView(query);
        TextView backupTitle=new TextView(this); backupTitle.setText("云端备份详情"); backupTitle.setTextSize(20); backupTitle.setTypeface(null,Typeface.BOLD); backupTitle.setPadding(0,24,0,8); root.addView(backupTitle);
        backups=card(root,"备份列表","请输入识别码后查询");
        Button refresh=new Button(this); refresh.setText("立即检测服务器和备份"); root.addView(refresh);
        TextView histTitle=new TextView(this); histTitle.setText("异常记录"); histTitle.setTextSize(19); histTitle.setTypeface(null,Typeface.BOLD); histTitle.setPadding(0,24,0,8); root.addView(histTitle);
        history=new TextView(this); history.setTextSize(13); history.setTextColor(0xff344054); root.addView(history);
        ScrollView scroll=new ScrollView(this); scroll.addView(root); setContentView(scroll);
        query.setOnClickListener(v->{String code=codeInput.getText().toString().trim(); if(code.isEmpty()){toast("请先输入备份识别码");return;} getPreferences(0).edit().putString("backup_code",code).apply(); loadBackups(code);});
        refresh.setOnClickListener(v->{checkNow(); String code=getPreferences(0).getString("backup_code",""); if(!code.isEmpty())loadBackups(code);});
        WorkManager.getInstance(this).enqueueUniqueWork("cloud-monitor-first-check",ExistingWorkPolicy.REPLACE,new OneTimeWorkRequest.Builder(MonitorWorker.class).build());
        WorkManager.getInstance(this).enqueueUniquePeriodicWork("cloud-monitor",ExistingPeriodicWorkPolicy.UPDATE,new PeriodicWorkRequest.Builder(MonitorWorker.class,15,TimeUnit.MINUTES).build());
        showHistory(); checkNow();
        String saved=getPreferences(0).getString("backup_code",""); if(!saved.isEmpty())loadBackups(saved);
    }
    TextView card(LinearLayout root,String label,String value) {
        TextView t=new TextView(this); t.setText(label+"\n"+value); t.setTextSize(17); t.setTextColor(0xff344054); t.setPadding(18,16,18,16);
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2); p.setMargins(0,14,0,0); t.setBackgroundColor(0xffffffff); root.addView(t,p); return t;
    }
    void createChannel(){if(Build.VERSION.SDK_INT>=26){NotificationChannel c=new NotificationChannel("cloud_alerts","云服务异常提醒",NotificationManager.IMPORTANCE_HIGH);c.setDescription("服务器离线和恢复通知");getSystemService(NotificationManager.class).createNotificationChannel(c);}}
    void toast(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
    void checkNow(){
        status.setText("服务器状态\n正在检测…");
        new Thread(()->{String result;int code=-1;try{HttpURLConnection c=(HttpURLConnection)new URL("https://121.37.133.217/health").openConnection();c.setConnectTimeout(8000);c.setReadTimeout(8000);code=c.getResponseCode();result=code==200?"在线":"HTTP "+code;c.disconnect();}catch(Exception e){result="连接失败："+e.getClass().getSimpleName();}
            final String r=result;final int h=code;runOnUiThread(()->{status.setText("服务器状态\n"+(h==200?"● 在线":"● 异常"));detail.setText("检测详情\n"+r+"\n接口：https://121.37.133.217/health");});}).start();
    }
    void loadBackups(String code){
        backups.setText("云端备份详情\n正在读取备份列表…");
        new Thread(()->{HttpURLConnection c=null;String output;
            try{c=(HttpURLConnection)new URL("https://121.37.133.217/backups").openConnection();c.setRequestMethod("POST");c.setConnectTimeout(10000);c.setReadTimeout(10000);c.setDoOutput(true);c.setRequestProperty("Content-Type","application/json; charset=utf-8");
                JSONObject req=new JSONObject();req.put("code",code);try(OutputStream os=c.getOutputStream()){os.write(req.toString().getBytes(StandardCharsets.UTF_8));}
                int statusCode=c.getResponseCode();InputStream is=statusCode>=200&&statusCode<300?c.getInputStream():c.getErrorStream();ByteArrayOutputStream bos=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n;while((n=is.read(buf))!=-1)bos.write(buf,0,n);
                JSONObject data=new JSONObject(new String(bos.toByteArray(),StandardCharsets.UTF_8));
                if(statusCode!=200||!data.optBoolean("success"))throw new Exception(data.optString("message",data.optString("error","查询失败")));
                JSONArray arr=data.optJSONArray("backups");if(arr==null)arr=data.optJSONArray("items");StringBuilder sb=new StringBuilder("云端备份详情\n备份数量："+(arr==null?0:arr.length())+" 条\n");
                if(arr==null||arr.length()==0)sb.append("\n暂无云端备份记录");else{sb.append("\n");for(int i=0;i<arr.length();i++){JSONObject item=arr.getJSONObject(i);sb.append(i+1).append(". ").append(item.optString("name","未命名备份")).append("\n   备份时间：").append(item.optString("createdAt","时间未知")).append("\n\n");}}
                output=sb.toString();
            }catch(Exception e){output="云端备份详情\n读取失败："+e.getMessage();}finally{if(c!=null)c.disconnect();}
            final String text=output;runOnUiThread(()->backups.setText(text));
        }).start();
    }
    @Override protected void onResume(){super.onResume();if(history!=null)showHistory();}
    void showHistory(){history.setText(getSharedPreferences(PREF,0).getString("history","暂无异常记录"));}
}
