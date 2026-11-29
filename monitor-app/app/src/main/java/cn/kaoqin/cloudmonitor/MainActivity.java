package cn.kaoqin.cloudmonitor;

import android.Manifest;
import android.app.Activity;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.widget.*;
import androidx.work.*;
import org.json.JSONArray;
import org.json.JSONObject;
import java.io.*;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.concurrent.TimeUnit;

public class MainActivity extends Activity {
    static final String PREF="monitor_events";
    static final String TOKEN="kqm_7c91e5a2b8d34f60_monitor_readonly_2026";
    final int BG=0xfff3f6fb, CARD=0xffffffff, INK=0xff17243a, MUTED=0xff748198, BLUE=0xff2864dc, GREEN=0xff15966b;
    TextView status, detail, history, backups, refreshed, resources, traffic, refreshLabel;
    ScrollView scroll; LinearLayout content;
    final Handler handler=new Handler(Looper.getMainLooper());
    final Runnable liveRefresh=new Runnable(){ public void run(){ if(!isFinishing()){ refreshAll(false); handler.postDelayed(this,60000); } } };

    @Override public void onCreate(Bundle b) {
        super.onCreate(b); createChannel();
        if(Build.VERSION.SDK_INT>=33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},10);

        LinearLayout page=new LinearLayout(this); page.setOrientation(LinearLayout.VERTICAL); page.setBackgroundColor(BG);
        scroll=new ScrollView(this); scroll.setFillViewport(true);
        content=new LinearLayout(this); content.setOrientation(LinearLayout.VERTICAL); content.setPadding(dp(18),dp(18),dp(18),dp(24));
        scroll.addView(content,new ScrollView.LayoutParams(-1,-2));
        page.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));

        // Premium cloud-console header
        LinearLayout hero=new LinearLayout(this); hero.setOrientation(LinearLayout.VERTICAL); hero.setPadding(dp(20),dp(20),dp(20),dp(20));
        hero.setBackground(round(0xff142b50,22));
        TextView eyebrow=txt("CLOUD OPERATIONS  /  考勤助手",11,0xffa9c2e9,false); hero.addView(eyebrow);
        TextView title=txt("云服务器监控",25,Color.WHITE,true); LinearLayout.LayoutParams tp=new LinearLayout.LayoutParams(-1,-2);tp.topMargin=dp(8);hero.addView(title,tp);
        TextView subtitle=txt("备份服务 · 资源状态 · 网络流量",13,0xffc5d4ea,false);LinearLayout.LayoutParams sp=new LinearLayout.LayoutParams(-1,-2);sp.topMargin=dp(5);hero.addView(subtitle,sp);
        LinearLayout statusRow=new LinearLayout(this);statusRow.setGravity(Gravity.CENTER_VERTICAL);statusRow.setPadding(dp(12),dp(10),dp(12),dp(10));statusRow.setBackground(round(0xff203e68,14));
        TextView dot=txt("●",15,0xff55d6a5,true);statusRow.addView(dot);
        status=txt("正在连接服务器…",14,Color.WHITE,true);LinearLayout.LayoutParams srp=new LinearLayout.LayoutParams(0,-2,1);srp.leftMargin=dp(8);statusRow.addView(status,srp);
        refreshLabel=txt("自动刷新 · 60 秒",11,0xffb9cbe4,false);statusRow.addView(refreshLabel);
        LinearLayout.LayoutParams hrp=new LinearLayout.LayoutParams(-1,-2);hrp.topMargin=dp(18);hero.addView(statusRow,hrp);
        content.addView(hero);

        LinearLayout actions=new LinearLayout(this);actions.setGravity(Gravity.CENTER_VERTICAL);actions.setPadding(0,dp(14),0,dp(6));
        Button refresh=actionButton("↻  立即刷新",BLUE,Color.WHITE);actions.addView(refresh,new LinearLayout.LayoutParams(0,dp(46),1));
        Button alert=actionButton("通知设置",0xffe7eefb,0xff31527f);LinearLayout.LayoutParams ap=new LinearLayout.LayoutParams(0,dp(46),1);ap.leftMargin=dp(10);actions.addView(alert,ap);
        content.addView(actions);
        refresh.setOnClickListener(v->refreshAll(true));
        alert.setOnClickListener(v->{if(Build.VERSION.SDK_INT>=26){IntentHelper.openNotificationSettings(this);}else toast("请在手机系统设置中允许本应用通知");});

        section("运行概览","SERVER HEALTH");
        detail=infoCard("连接检测","等待检测结果","HTTPS · /health");
        section("资源使用","COMPUTE");
        resources=infoCard("服务器资源","正在读取 CPU、内存和磁盘…","CPU  /  MEMORY  /  DISK");
        section("网络流量","NETWORK TRAFFIC");
        traffic=infoCard("网卡与计费流量","正在读取网络统计…","网卡统计与华为云账单分开展示");
        section("云端备份","CLOUD BACKUP");
        refreshed=txt("最近更新：等待首次同步",11,MUTED,false);LinearLayout.LayoutParams rfp=new LinearLayout.LayoutParams(-1,-2);rfp.topMargin=dp(2);rfp.bottomMargin=dp(8);content.addView(refreshed,rfp);
        backups=infoCard("备份记录","正在读取云端备份…","最多显示最近 100 条记录");
        section("异常与恢复记录","EVENT LOG");
        history=infoCard("运行事件","暂无异常记录","服务器异常和恢复事件");

        // Functional bottom navigation: scrolls to real content sections.
        LinearLayout nav=new LinearLayout(this);nav.setBackgroundColor(Color.WHITE);nav.setPadding(dp(8),dp(8),dp(8),dp(8));
        String[] labels={"总览","备份","流量","事件"};int[] targets={0,1,2,3};
        for(int i=0;i<labels.length;i++){final int index=i;Button n=navButton(labels[i],i==0);LinearLayout.LayoutParams np=new LinearLayout.LayoutParams(0,dp(48),1);nav.addView(n,np);n.setOnClickListener(v->jumpToSection(targets[index]));}
        page.addView(nav,new LinearLayout.LayoutParams(-1,-2));
        setContentView(page);

        WorkManager.getInstance(this).enqueueUniqueWork("cloud-monitor-first-check",ExistingWorkPolicy.KEEP,new OneTimeWorkRequest.Builder(MonitorWorker.class).build());
        WorkManager.getInstance(this).enqueueUniquePeriodicWork("cloud-monitor",ExistingPeriodicWorkPolicy.UPDATE,new PeriodicWorkRequest.Builder(MonitorWorker.class,15,TimeUnit.MINUTES).build());
        showHistory();
        refreshAll(false);
    }

    // Navigation anchors in order: health, resources, traffic, backups, events.
    void jumpToSection(int index){
        View target;
        switch(index){case 1:target=backups;break;case 2:target=traffic;break;case 3:target=history;break;default:target=detail;}
        scroll.post(()->scroll.smoothScrollTo(0,Math.max(0,target.getTop()-dp(18))));
    }
    void section(String title,String english){
        LinearLayout row=new LinearLayout(this);row.setGravity(Gravity.CENTER_VERTICAL);row.setPadding(dp(2),dp(22),dp(2),dp(8));
        TextView t=txt(title,18,INK,true);row.addView(t,new LinearLayout.LayoutParams(0,-2,1));
        TextView e=txt(english,9,0xff98a5b8,true);row.addView(e);content.addView(row);
    }
    TextView infoCard(String title,String body,String foot){
        LinearLayout box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(dp(16),dp(15),dp(16),dp(15));box.setBackground(round(CARD,17));
        TextView h=txt(title,13,MUTED,true);box.addView(h);
        TextView value=txt(body,15,INK,false);value.setLineSpacing(dp(4),1f);LinearLayout.LayoutParams vp=new LinearLayout.LayoutParams(-1,-2);vp.topMargin=dp(9);box.addView(value,vp);
        TextView f=txt(foot,10,0xff96a2b4,false);LinearLayout.LayoutParams fp=new LinearLayout.LayoutParams(-1,-2);fp.topMargin=dp(10);box.addView(f,fp);
        LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.bottomMargin=dp(3);content.addView(box,p);return value;
    }
    TextView txt(String s,int size,int color,boolean bold){TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(color);if(bold)t.setTypeface(Typeface.DEFAULT,Typeface.BOLD);return t;}
    GradientDrawable round(int color,int radius){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(radius));return d;}
    int dp(float v){return (int)(v*getResources().getDisplayMetrics().density+0.5f);}
    Button actionButton(String label,int bg,int fg){Button b=new Button(this);b.setText(label);b.setTextSize(13);b.setTextColor(fg);b.setAllCaps(false);b.setBackground(round(bg,13));b.setPadding(dp(8),0,dp(8),0);return b;}
    Button navButton(String label,boolean selected){Button b=new Button(this);b.setText(label);b.setTextSize(12);b.setAllCaps(false);b.setTextColor(selected?BLUE:MUTED);b.setBackground(round(selected?0xffedf3ff:Color.WHITE,12));return b;}
    void createChannel(){if(Build.VERSION.SDK_INT>=26){NotificationChannel c=new NotificationChannel("cloud_alerts","云服务异常提醒",NotificationManager.IMPORTANCE_HIGH);c.setDescription("服务器离线和恢复通知");getSystemService(NotificationManager.class).createNotificationChannel(c);}}
    void toast(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
    void refreshAll(boolean manual){
        if(manual){refreshLabel.setText("正在同步…");}
        checkNow();loadBackups();loadResources();loadTraffic();
    }
    void checkNow(){
        new Thread(()->{String result;int code=-1;try{HttpURLConnection c=(HttpURLConnection)new URL("https://121.37.133.217/health").openConnection();c.setConnectTimeout(8000);c.setReadTimeout(8000);code=c.getResponseCode();result=code==200?"在线":"HTTP "+code;c.disconnect();}catch(Exception e){result="连接失败："+e.getClass().getSimpleName();}
            final String r=result;final int h=code;runOnUiThread(()->{status.setText(h==200?"服务器运行正常":"服务器连接异常");detail.setText(r+"\n监测地址：121.37.133.217  ·  HTTPS");});}).start();
    }
    void loadBackups(){
        new Thread(()->{HttpURLConnection c=null;String output;
            try{c=(HttpURLConnection)new URL("https://121.37.133.217/monitor/backups").openConnection();c.setRequestMethod("GET");c.setConnectTimeout(10000);c.setReadTimeout(10000);c.setRequestProperty("X-Monitor-Token",TOKEN);
                int sc=c.getResponseCode();InputStream is=sc>=200&&sc<300?c.getInputStream():c.getErrorStream();ByteArrayOutputStream bos=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n;while((n=is.read(buf))!=-1)bos.write(buf,0,n);
                JSONObject data=new JSONObject(new String(bos.toByteArray(),StandardCharsets.UTF_8));if(sc!=200||!data.optBoolean("success"))throw new Exception(data.optString("message",data.optString("error","查询失败")));
                JSONArray arr=data.optJSONArray("backups");StringBuilder sb=new StringBuilder("共 "+data.optInt("total",arr==null?0:arr.length())+" 条备份记录");
                if(arr==null||arr.length()==0)sb.append("\n\n暂无云端备份");else for(int i=0;i<arr.length();i++){JSONObject item=arr.getJSONObject(i);sb.append("\n\n").append(String.format(Locale.getDefault(),"%02d",i+1)).append("  ").append(item.optString("name","未命名备份")).append("\n      ").append(item.optString("createdAt","时间未知"));}
                output=sb.toString();
            }catch(Exception e){output="备份列表暂时无法读取\n"+e.getMessage();}finally{if(c!=null)c.disconnect();}
            final String text=output;runOnUiThread(()->{backups.setText(text);refreshed.setText("最近同步  "+new java.text.SimpleDateFormat("MM-dd  HH:mm:ss",Locale.getDefault()).format(new java.util.Date()));});
        }).start();
    }
    String formatBytes(long n){if(n<1024)return n+" B";double v=n/1024.0;String[] u={"KB","MB","GB","TB"};int i=0;while(v>=1024&&i<u.length-1){v/=1024;i++;}return String.format(Locale.getDefault(),"%.1f %s",v,u[i]);}
    void loadResources(){
        new Thread(()->{HttpURLConnection c=null;String output;
            try{c=(HttpURLConnection)new URL("https://121.37.133.217/monitor/resources").openConnection();c.setRequestMethod("GET");c.setConnectTimeout(10000);c.setReadTimeout(10000);c.setRequestProperty("X-Monitor-Token",TOKEN);
                int sc=c.getResponseCode();InputStream is=sc>=200&&sc<300?c.getInputStream():c.getErrorStream();ByteArrayOutputStream bos=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n;while((n=is.read(buf))!=-1)bos.write(buf,0,n);
                JSONObject data=new JSONObject(new String(bos.toByteArray(),StandardCharsets.UTF_8));if(sc!=200||!data.optBoolean("success"))throw new Exception(data.optString("error","资源查询失败"));
                JSONObject mem=data.getJSONObject("memory"),disk=data.getJSONObject("disk");long up=data.optLong("uptimeSeconds",0);
                output="CPU 使用率    "+data.optDouble("cpuPercent",0)+"%\n内存使用    "+formatBytes(mem.optLong("usedBytes"))+" / "+formatBytes(mem.optLong("totalBytes"))+"   "+mem.optDouble("usedPercent",0)+"%\n磁盘使用    "+formatBytes(disk.optLong("usedBytes"))+" / "+formatBytes(disk.optLong("totalBytes"))+"   "+disk.optDouble("usedPercent",0)+"%\n可用空间    "+formatBytes(disk.optLong("freeBytes"))+"\n运行时长    "+(up/86400)+" 天 "+((up%86400)/3600)+" 小时";
            }catch(Exception e){output="资源数据暂时无法读取\n"+e.getMessage();}finally{if(c!=null)c.disconnect();}
            final String text=output;runOnUiThread(()->resources.setText(text));
        }).start();
    }
    void loadTraffic(){
        new Thread(()->{HttpURLConnection c=null;String output;
            try{c=(HttpURLConnection)new URL("https://121.37.133.217/monitor/traffic").openConnection();c.setRequestMethod("GET");c.setConnectTimeout(10000);c.setReadTimeout(10000);c.setRequestProperty("X-Monitor-Token",TOKEN);
                int sc=c.getResponseCode();InputStream is=sc>=200&&sc<300?c.getInputStream():c.getErrorStream();ByteArrayOutputStream bos=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n;while((n=is.read(buf))!=-1)bos.write(buf,0,n);
                JSONObject data=new JSONObject(new String(bos.toByteArray(),StandardCharsets.UTF_8));if(sc!=200||!data.optBoolean("success"))throw new Exception(data.optString("error","流量查询失败"));
                JSONObject billing=data.optJSONObject("billing");
                output="当前下载    "+formatBytes((long)data.optDouble("rxBytesPerSecond",0))+"/秒\n当前上传    "+formatBytes((long)data.optDouble("txBytesPerSecond",0))+"/秒\n\n今日下载    "+formatBytes(data.optLong("dayRxBytesObserved"))+"\n今日上传    "+formatBytes(data.optLong("dayTxBytesObserved"))+"\n本月下载    "+formatBytes(data.optLong("monthRxBytesObserved"))+"\n本月上传    "+formatBytes(data.optLong("monthTxBytesObserved"))+"\n\n华为云计费流量\n"+(billing!=null&&billing.optBoolean("available")?"已接入，等待账单数据":billing==null?"暂不可用":billing.optString("message","尚未配置账单 API 授权"));
            }catch(Exception e){output="网络流量暂时无法读取\n"+e.getMessage();}finally{if(c!=null)c.disconnect();}
            final String text=output;runOnUiThread(()->traffic.setText(text));
        }).start();
    }
    @Override protected void onResume(){super.onResume();if(status!=null){refreshAll(false);handler.removeCallbacks(liveRefresh);handler.postDelayed(liveRefresh,60000);}}
    @Override protected void onPause(){super.onPause();handler.removeCallbacks(liveRefresh);}
    void showHistory(){history.setText(getSharedPreferences(PREF,0).getString("history","暂无异常记录"));}
    static class IntentHelper{
        static void openNotificationSettings(Activity a){try{android.content.Intent i=new android.content.Intent("android.settings.APP_NOTIFICATION_SETTINGS");i.putExtra("android.provider.extra.APP_PACKAGE",a.getPackageName());a.startActivity(i);}catch(Exception e){Toast.makeText(a,"请在系统设置中管理通知权限",Toast.LENGTH_SHORT).show();}}
    }
}
