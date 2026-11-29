package cn.kaoqin.cloudmonitor;

import android.Manifest;
import android.app.Activity;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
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
    TextView status, detail, history, backups, refreshed, resources, traffic;
    final Handler handler=new Handler(Looper.getMainLooper());
    final Runnable liveRefresh=new Runnable(){ public void run(){ if(!isFinishing()){ checkNow(); loadBackups(); loadResources(); loadTraffic(); handler.postDelayed(this,60000); } } };
    @Override public void onCreate(Bundle b) {
        super.onCreate(b); createChannel();
        if (Build.VERSION.SDK_INT>=33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},10);
        LinearLayout root=new LinearLayout(this); root.setOrientation(1); root.setPadding(24,28,24,24); root.setBackgroundColor(0xfff5f7fa);
        TextView title=new TextView(this); title.setText("华为云备份监控"); title.setTextSize(23); title.setTypeface(null,Typeface.BOLD); title.setTextColor(0xff182230); root.addView(title);
        TextView sub=new TextView(this); sub.setText("考勤助手 · 服务器与云备份监测"); sub.setTextSize(14); sub.setTextColor(0xff667085); root.addView(sub);
        status=card(root,"服务器状态","正在检测…");
        detail=card(root,"检测详情","连接华为云 HTTPS 健康接口");
        TextView resourceTitle=new TextView(this); resourceTitle.setText("服务器资源"); resourceTitle.setTextSize(20); resourceTitle.setTypeface(null,Typeface.BOLD); resourceTitle.setPadding(0,24,0,8); root.addView(resourceTitle);
        resources=card(root,"资源使用情况","正在获取 CPU、内存和磁盘数据…");
        TextView trafficTitle=new TextView(this); trafficTitle.setText("网络流量"); trafficTitle.setTextSize(20); trafficTitle.setTypeface(null,Typeface.BOLD); trafficTitle.setPadding(0,24,0,8); root.addView(trafficTitle);
        traffic=card(root,"网卡流量统计","正在获取上传、下载流量…");
        TextView backupTitle=new TextView(this); backupTitle.setText("云端备份详情"); backupTitle.setTextSize(20); backupTitle.setTypeface(null,Typeface.BOLD); backupTitle.setPadding(0,24,0,8); root.addView(backupTitle);
        refreshed=new TextView(this); refreshed.setText("更新时间：正在获取"); refreshed.setTextSize(12); refreshed.setTextColor(0xff667085); refreshed.setPadding(2,6,2,0); root.addView(refreshed);
        backups=card(root,"备份列表","正在自动读取云端备份记录…");
        Button refresh=new Button(this); refresh.setText("立即检测服务器和备份"); root.addView(refresh);
        TextView histTitle=new TextView(this); histTitle.setText("异常记录"); histTitle.setTextSize(19); histTitle.setTypeface(null,Typeface.BOLD); histTitle.setPadding(0,24,0,8); root.addView(histTitle);
        history=new TextView(this); history.setTextSize(13); history.setTextColor(0xff344054); root.addView(history);
        ScrollView scroll=new ScrollView(this); scroll.addView(root); setContentView(scroll);
        refresh.setOnClickListener(v->{checkNow(); loadBackups(); loadResources(); loadTraffic();});
        WorkManager.getInstance(this).enqueueUniqueWork("cloud-monitor-first-check",ExistingWorkPolicy.REPLACE,new OneTimeWorkRequest.Builder(MonitorWorker.class).build());
        WorkManager.getInstance(this).enqueueUniquePeriodicWork("cloud-monitor",ExistingPeriodicWorkPolicy.UPDATE,new PeriodicWorkRequest.Builder(MonitorWorker.class,15,TimeUnit.MINUTES).build());
        showHistory(); checkNow();
        loadBackups();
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
    void loadBackups(){
        backups.setText("正在更新备份记录…");
        new Thread(()->{HttpURLConnection c=null;String output;
            try{c=(HttpURLConnection)new URL("https://121.37.133.217/monitor/backups").openConnection();c.setRequestMethod("GET");c.setConnectTimeout(10000);c.setReadTimeout(10000);c.setRequestProperty("X-Monitor-Token","kqm_7c91e5a2b8d34f60_monitor_readonly_2026");
                int statusCode=c.getResponseCode();InputStream is=statusCode>=200&&statusCode<300?c.getInputStream():c.getErrorStream();ByteArrayOutputStream bos=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n;while((n=is.read(buf))!=-1)bos.write(buf,0,n);
                JSONObject data=new JSONObject(new String(bos.toByteArray(),StandardCharsets.UTF_8));
                if(statusCode!=200||!data.optBoolean("success"))throw new Exception(data.optString("message",data.optString("error","查询失败")));
                JSONArray arr=data.optJSONArray("backups");StringBuilder sb=new StringBuilder("备份总数量："+data.optInt("total",arr==null?0:arr.length())+" 条\n");
                if(arr==null||arr.length()==0)sb.append("\n暂无云端备份记录");else{sb.append("\n");for(int i=0;i<arr.length();i++){JSONObject item=arr.getJSONObject(i);sb.append(i+1).append(". ").append(item.optString("name","未命名备份")).append("\n备份时间：").append(item.optString("createdAt","时间未知")).append("\n\n");}}
                output=sb.toString();
            }catch(Exception e){output="云端备份详情\n读取失败："+e.getMessage();}finally{if(c!=null)c.disconnect();}
            final String text=output;runOnUiThread(()->{backups.setText(text); if(refreshed!=null)refreshed.setText("最近更新："+new java.text.SimpleDateFormat("HH:mm:ss",java.util.Locale.getDefault()).format(new java.util.Date()));});
        }).start();
    }
    String formatBytes(long n){if(n<1024)return n+" B";double v=n/1024.0;String[] u={"KB","MB","GB","TB"};int i=0;while(v>=1024&&i<u.length-1){v/=1024;i++;}return String.format(java.util.Locale.getDefault(),"%.1f %s",v,u[i]);}
    void loadResources(){
        resources.setText("正在获取服务器资源数据…");
        new Thread(()->{HttpURLConnection c=null;String output;
            try{c=(HttpURLConnection)new URL("https://121.37.133.217/monitor/resources").openConnection();c.setRequestMethod("GET");c.setConnectTimeout(10000);c.setReadTimeout(10000);c.setRequestProperty("X-Monitor-Token","kqm_7c91e5a2b8d34f60_monitor_readonly_2026");
                int statusCode=c.getResponseCode();InputStream is=statusCode>=200&&statusCode<300?c.getInputStream():c.getErrorStream();ByteArrayOutputStream bos=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n;while((n=is.read(buf))!=-1)bos.write(buf,0,n);
                JSONObject data=new JSONObject(new String(bos.toByteArray(),StandardCharsets.UTF_8));if(statusCode!=200||!data.optBoolean("success"))throw new Exception(data.optString("error","资源查询失败"));
                JSONObject mem=data.getJSONObject("memory"),disk=data.getJSONObject("disk");long up=data.optLong("uptimeSeconds",0);
                output="CPU 使用率："+data.optDouble("cpuPercent",0)+"%\n内存："+formatBytes(mem.optLong("usedBytes"))+" / "+formatBytes(mem.optLong("totalBytes"))+"（"+mem.optDouble("usedPercent",0)+"%）\n磁盘："+formatBytes(disk.optLong("usedBytes"))+" / "+formatBytes(disk.optLong("totalBytes"))+"（"+disk.optDouble("usedPercent",0)+"%）\n磁盘剩余："+formatBytes(disk.optLong("freeBytes"))+"\n运行时间："+(up/86400)+" 天 "+((up%86400)/3600)+" 小时";
            }catch(Exception e){output="资源读取失败："+e.getMessage();}finally{if(c!=null)c.disconnect();}
            final String text=output;runOnUiThread(()->resources.setText(text));
        }).start();
    }
    void loadTraffic(){
        traffic.setText("正在读取网卡流量…");
        new Thread(()->{HttpURLConnection c=null;String output;
            try{c=(HttpURLConnection)new URL("https://121.37.133.217/monitor/traffic").openConnection();c.setRequestMethod("GET");c.setConnectTimeout(10000);c.setReadTimeout(10000);c.setRequestProperty("X-Monitor-Token","kqm_7c91e5a2b8d34f60_monitor_readonly_2026");
                int statusCode=c.getResponseCode();InputStream is=statusCode>=200&&statusCode<300?c.getInputStream():c.getErrorStream();ByteArrayOutputStream bos=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n;while((n=is.read(buf))!=-1)bos.write(buf,0,n);
                JSONObject data=new JSONObject(new String(bos.toByteArray(),StandardCharsets.UTF_8));if(statusCode!=200||!data.optBoolean("success"))throw new Exception(data.optString("error","流量查询失败"));
                JSONObject billing=data.optJSONObject("billing");
                output="网卡累计（自本次开机）：\\n下载："+formatBytes(data.optLong("interfaceRxBytesSinceBoot"))+"\\n上传："+formatBytes(data.optLong("interfaceTxBytesSinceBoot"))+"\\n\\n监控采样累计：\\n今日下载："+formatBytes(data.optLong("dayRxBytesObserved"))+"\\n今日上传："+formatBytes(data.optLong("dayTxBytesObserved"))+"\\n本月下载："+formatBytes(data.optLong("monthRxBytesObserved"))+"\\n本月上传："+formatBytes(data.optLong("monthTxBytesObserved"))+"\\n\\n当前采样速度：\\n下载："+formatBytes((long)data.optDouble("rxBytesPerSecond",0))+"/秒\\n上传："+formatBytes((long)data.optDouble("txBytesPerSecond",0))+"/秒\\n\\n华为云计费流量：\\n"+(billing!=null&&billing.optBoolean("available")?"已接入，待返回账单数据":billing==null?"暂不可用":billing.optString("message","暂未授权"));
            }catch(Exception e){output="流量读取失败："+e.getMessage();}finally{if(c!=null)c.disconnect();}
            final String text=output;runOnUiThread(()->traffic.setText(text));
        }).start();
    }
    @Override protected void onResume(){super.onResume();if(history!=null){showHistory();checkNow();loadBackups();loadResources();loadTraffic();handler.removeCallbacks(liveRefresh);handler.postDelayed(liveRefresh,60000);}}
    @Override protected void onPause(){super.onPause();handler.removeCallbacks(liveRefresh);}
    void showHistory(){history.setText(getSharedPreferences(PREF,0).getString("history","暂无异常记录"));}
}
