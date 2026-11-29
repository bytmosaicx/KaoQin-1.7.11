package cn.kaoqin.cloudmonitor;

import android.Manifest;
import android.app.Activity;
import android.app.DatePickerDialog;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.os.Bundle;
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
import java.text.SimpleDateFormat;
import java.util.*;
import java.util.concurrent.TimeUnit;

public class MainActivity extends Activity {
    static final String PREF="monitor_events";
    static final String TOKEN="kqm_7c91e5a2b8d34f60_monitor_readonly_2026";
    final int BG=0xffedf3fb, WHITE=Color.WHITE, NAVY=0xff102e59, BLUE=0xff1677f2, INK=0xff172b4d, MUTED=0xff667995, GREEN=0xff16a36a, ORANGE=0xffe99a22, RED=0xffd94b55;
    LinearLayout root, content, nav;
    ScrollView scroll;
    TextView serverState, updateTime, resourceText, trafficText, backupText, eventText, expiryText;
    TextView cpuValue, memValue, diskValue, billingValue, downloadSpeed, uploadSpeed, userStatsText, userEventsText;
    ProgressBar cpuBar, memBar, diskBar;
    final android.os.Handler handler=new android.os.Handler(android.os.Looper.getMainLooper());
    final Runnable autoRefresh=new Runnable(){ public void run(){ if(!isFinishing()){ refreshAll(false); handler.postDelayed(this,60000); } } };

    @Override public void onCreate(Bundle state){
        super.onCreate(state); createChannel();
        if(Build.VERSION.SDK_INT>=33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)!=PackageManager.PERMISSION_GRANTED)
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS},10);
        root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);root.setBackgroundColor(BG);
        scroll=new ScrollView(this);scroll.setFillViewport(false);
        content=new LinearLayout(this);content.setOrientation(LinearLayout.VERTICAL);content.setPadding(dp(14),dp(12),dp(14),dp(18));
        scroll.addView(content,new ScrollView.LayoutParams(-1,-2));
        root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        buildHeader();
        buildQuickActions();
        buildResources();
        buildTraffic();
        buildBackups();
        buildExpiry();
        buildEvents();
        buildUsers();
        buildBottomNav();
        setContentView(root);
        WorkManager.getInstance(this).enqueueUniqueWork("cloud-monitor-first-check",ExistingWorkPolicy.KEEP,new OneTimeWorkRequest.Builder(MonitorWorker.class).build());
        WorkManager.getInstance(this).enqueueUniquePeriodicWork("cloud-monitor",ExistingPeriodicWorkPolicy.UPDATE,new PeriodicWorkRequest.Builder(MonitorWorker.class,15,TimeUnit.MINUTES).build());
        showEvents(); refreshAll(false);
    }

    void buildHeader(){
        LinearLayout hero=new LinearLayout(this);hero.setOrientation(LinearLayout.VERTICAL);hero.setPadding(dp(20),dp(18),dp(20),dp(18));
        hero.setBackground(new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{0xff092b5c,0xff1255a0}));
        TextView brand=text("☁  华为云  |  考勤助手运维监控",13,0xffd5e6ff,true);hero.addView(brand);
        LinearLayout titleRow=new LinearLayout(this);titleRow.setGravity(Gravity.CENTER_VERTICAL);
        LinearLayout titles=new LinearLayout(this);titles.setOrientation(LinearLayout.VERTICAL);
        TextView title=text("云服务器监控",26,WHITE,true);titles.addView(title);
        TextView sub=text("备份服务 · 资源监控 · 流量统计 · 安全预警",12,0xffd1e2fa,false);LinearLayout.LayoutParams subp=new LinearLayout.LayoutParams(-1,-2);subp.topMargin=dp(4);titles.addView(sub,subp);
        titleRow.addView(titles,new LinearLayout.LayoutParams(0,-2,1));
        Button settings=smallButton("⚙",0xff244d80,WHITE);titleRow.addView(settings);settings.setOnClickListener(v->showSettings());
        LinearLayout.LayoutParams trp=new LinearLayout.LayoutParams(-1,-2);trp.topMargin=dp(13);hero.addView(titleRow,trp);
        LinearLayout statusLine=new LinearLayout(this);statusLine.setGravity(Gravity.CENTER_VERTICAL);statusLine.setPadding(dp(12),dp(10),dp(10),dp(10));statusLine.setBackground(round(0xff174477,18));
        serverState=text("●  正在检测服务器",13,WHITE,true);statusLine.addView(serverState,new LinearLayout.LayoutParams(0,-2,1));
        Button refresh=smallButton("↻ 刷新",0xff1677f2,WHITE);statusLine.addView(refresh);refresh.setOnClickListener(v->refreshAll(true));
        LinearLayout.LayoutParams slp=new LinearLayout.LayoutParams(-1,-2);slp.topMargin=dp(16);hero.addView(statusLine,slp);
        updateTime=text("最近更新：等待同步",10,0xffc4d8f2,false);LinearLayout.LayoutParams utp=new LinearLayout.LayoutParams(-1,-2);utp.topMargin=dp(8);hero.addView(updateTime,utp);
        content.addView(hero);
    }

    void buildQuickActions(){
        LinearLayout card=card();LinearLayout row=new LinearLayout(this);row.setGravity(Gravity.CENTER);
        String[] names={"资源监控","云端备份","网络流量","到期信息","异常记录"};String[] icons={"▤","☁","⇅","▣","♧"};int[] colors={0xff1677f2,0xff8855d8,0xff10a878,0xffe89a25,0xffd84d5a};
        for(int i=0;i<names.length;i++){final int target=i;LinearLayout item=new LinearLayout(this);item.setOrientation(LinearLayout.VERTICAL);item.setGravity(Gravity.CENTER);TextView ic=text(icons[i],22,colors[i],true);ic.setGravity(Gravity.CENTER);ic.setBackground(round(0xffedf4ff,30));item.addView(ic,new LinearLayout.LayoutParams(dp(44),dp(44)));TextView label=text(names[i],10,INK,true);label.setGravity(Gravity.CENTER);LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.topMargin=dp(6);item.addView(label,lp);row.addView(item,new LinearLayout.LayoutParams(0,-2,1));item.setClickable(true);item.setFocusable(true);item.setOnClickListener(v->goSection(target));}
        card.addView(row);content.addView(card,sectionMargin());
    }

    void buildResources(){
        LinearLayout box=card();sectionTitle(box,"服务器资源","SERVER RESOURCES");
        LinearLayout metrics=new LinearLayout(this);metrics.setGravity(Gravity.CENTER);
        cpuValue=text("--",20,INK,true);memValue=text("--",20,INK,true);diskValue=text("--",20,INK,true);
        cpuBar=bar();memBar=bar();diskBar=bar();
        metrics.addView(metric("CPU 使用率",cpuValue,cpuBar),new LinearLayout.LayoutParams(0,-2,1));
        metrics.addView(metric("内存使用率",memValue,memBar),new LinearLayout.LayoutParams(0,-2,1));
        metrics.addView(metric("磁盘使用率",diskValue,diskBar),new LinearLayout.LayoutParams(0,-2,1));
        box.addView(metrics);
        resourceText=text("正在获取服务器资源…",11,MUTED,false);LinearLayout.LayoutParams rp=new LinearLayout.LayoutParams(-1,-2);rp.topMargin=dp(8);box.addView(resourceText,rp);
        content.addView(box,sectionMargin());
    }

    LinearLayout metric(String label,TextView value,ProgressBar progress){
        LinearLayout col=new LinearLayout(this);col.setOrientation(LinearLayout.VERTICAL);col.setGravity(Gravity.CENTER);col.setPadding(dp(5),dp(8),dp(5),dp(8));
        TextView l=text(label,10,MUTED,true);l.setGravity(Gravity.CENTER);col.addView(l);
        value.setGravity(Gravity.CENTER);LinearLayout.LayoutParams vp=new LinearLayout.LayoutParams(-1,-2);vp.topMargin=dp(7);col.addView(value,vp);
        LinearLayout.LayoutParams bp=new LinearLayout.LayoutParams(-1,dp(7));bp.topMargin=dp(8);col.addView(progress,bp);return col;
    }
    ProgressBar bar(){ProgressBar p=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);p.setMax(100);p.setProgress(0);p.setProgressTintList(android.content.res.ColorStateList.valueOf(BLUE));p.setProgressBackgroundTintList(android.content.res.ColorStateList.valueOf(0xffe2eaf5));return p;}

    void buildTraffic(){
        LinearLayout box=card();sectionTitle(box,"网络流量","NETWORK TRAFFIC");
        LinearLayout speed=new LinearLayout(this);speed.setGravity(Gravity.CENTER);
        speed.addView(speedTile("↓ 下载速度","--",GREEN),new LinearLayout.LayoutParams(0,-2,1));
        speed.addView(speedTile("↑ 上传速度","--",BLUE),new LinearLayout.LayoutParams(0,-2,1));
        box.addView(speed);
        View line=new View(this);line.setBackgroundColor(0xffe8eef7);LinearLayout.LayoutParams linep=new LinearLayout.LayoutParams(-1,dp(1));linep.setMargins(0,dp(12),0,dp(10));box.addView(line,linep);
        trafficText=text("正在读取网卡统计…",12,INK,false);trafficText.setLineSpacing(dp(4),1f);box.addView(trafficText);
        LinearLayout bill=cardInner();sectionTitle(bill,"华为云计费流量","CLOUD BILLING");billingValue=text("尚未配置华为云账单 API 授权",12,MUTED,false);bill.addView(billingValue);
        Button configure=action("账单授权说明",0xffeaf2ff,BLUE);LinearLayout.LayoutParams cp=new LinearLayout.LayoutParams(-1,dp(42));cp.topMargin=dp(10);bill.addView(configure,cp);configure.setOnClickListener(v->showBillingInfo());
        LinearLayout.LayoutParams bp=new LinearLayout.LayoutParams(-1,-2);bp.topMargin=dp(12);box.addView(bill,bp);
        content.addView(box,sectionMargin());
    }
    LinearLayout speedTile(String label,String value,int color){LinearLayout c=new LinearLayout(this);c.setOrientation(LinearLayout.VERTICAL);c.setGravity(Gravity.CENTER);TextView v=text(value,20,color,true);if(label.contains("下载"))downloadSpeed=v;else if(label.contains("上传"))uploadSpeed=v;c.addView(v);TextView l=text(label,10,MUTED,false);c.addView(l);return c;}

    void buildBackups(){
        LinearLayout box=card();sectionTitle(box,"云端备份","CLOUD BACKUPS");
        LinearLayout top=new LinearLayout(this);top.setGravity(Gravity.CENTER_VERTICAL);
        TextView tip=text("最近备份记录",11,MUTED,false);top.addView(tip,new LinearLayout.LayoutParams(0,-2,1));
        Button refresh=smallButton("↻ 更新",0xffedf4ff,BLUE);top.addView(refresh);refresh.setOnClickListener(v->loadBackups());
        box.addView(top);backupText=text("正在读取备份记录…",12,INK,false);backupText.setLineSpacing(dp(5),1f);LinearLayout.LayoutParams bp=new LinearLayout.LayoutParams(-1,-2);bp.topMargin=dp(10);box.addView(backupText,bp);
        content.addView(box,sectionMargin());
    }

    void buildExpiry(){
        LinearLayout box=card();sectionTitle(box,"服务器到期提醒","EXPIRY REMINDER");
        expiryText=text("尚未设置服务器到期日期",13,INK,true);box.addView(expiryText);
        Button set=action("设置到期日期",0xffeaf2ff,BLUE);LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,dp(42));p.topMargin=dp(10);box.addView(set,p);set.setOnClickListener(v->chooseExpiry());
        updateExpiry();content.addView(box,sectionMargin());
    }

    void buildEvents(){
        LinearLayout box=card();sectionTitle(box,"异常与恢复记录","EVENTS");
        eventText=text("暂无异常记录",12,INK,false);eventText.setLineSpacing(dp(4),1f);box.addView(eventText);
        Button open=action("查看完整事件记录",0xfff1f4f9,INK);LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,dp(42));p.topMargin=dp(10);box.addView(open,p);open.setOnClickListener(v->showFullEvents());
        content.addView(box,sectionMargin());
    }

    void buildUsers(){
        LinearLayout box=card();sectionTitle(box,"用户与账号","USER ACCOUNTS");
        userStatsText=text("正在读取用户统计…",13,INK,true);box.addView(userStatsText);
        userEventsText=text("正在读取注册、绑定和恢复事件…",12,MUTED,false);userEventsText.setLineSpacing(dp(4),1f);
        LinearLayout.LayoutParams ep=new LinearLayout.LayoutParams(-1,-2);ep.topMargin=dp(10);box.addView(userEventsText,ep);
        Button refresh=action("刷新用户事件",0xffeaf2ff,BLUE);LinearLayout.LayoutParams rp=new LinearLayout.LayoutParams(-1,dp(42));rp.topMargin=dp(10);box.addView(refresh,rp);refresh.setOnClickListener(v->loadUsers());
        content.addView(box,sectionMargin());
    }
    void loadUsers(){new Thread(()->{String stats,events;try{JSONObject data=new JSONObject(request("/monitor/users"));if(!data.optBoolean("success"))throw new Exception("读取失败");stats="累计注册："+data.optInt("registeredUsers")+"    已绑定手机："+data.optInt("boundUsers")+"\n今日注册："+data.optInt("todayRegistered")+"    今日恢复成功："+data.optInt("todayRestores");JSONArray a=data.optJSONArray("events");StringBuilder b=new StringBuilder();if(a==null||a.length()==0)b.append("暂无用户事件");else for(int i=0;i<a.length();i++){JSONObject e=a.getJSONObject(i);b.append("\n").append(e.optString("createdAt")).append("  ").append(e.optString("label")).append("  ").append(e.optString("status")).append("\n用户：").append(e.optString("userRef"));if(!e.optString("phone").isEmpty())b.append("  手机：").append(e.optString("phone"));if(!e.optString("detail").isEmpty())b.append("\n").append(e.optString("detail"));b.append("\n");}events=b.toString();}catch(Exception ex){stats="用户统计暂不可用："+ex.getMessage();events="事件记录暂不可用";}final String st=stats,ev=events;runOnUiThread(()->{userStatsText.setText(st);userEventsText.setText(ev);});}).start();}

    void buildBottomNav(){
        nav=new LinearLayout(this);nav.setBackgroundColor(WHITE);nav.setElevation(dp(10));nav.setPadding(dp(5),dp(7),dp(5),dp(7));
        String[] labels={"总览","备份","流量","用户","我的"};int[] targets={-1,1,2,4,5};
        for(int i=0;i<labels.length;i++){final int idx=i;Button b=navButton(labels[i],i==0);nav.addView(b,new LinearLayout.LayoutParams(0,dp(48),1));b.setOnClickListener(v->{if(idx==4)showSettings();else if(idx==0)scroll.smoothScrollTo(0,0);else goSection(targets[idx]);});}
        root.addView(nav,new LinearLayout.LayoutParams(-1,-2));
    }

    void goSection(int i){View target;switch(i){case 0:target=cpuValue;break;case 1:target=backupText;break;case 2:target=trafficText;break;case 3:target=expiryText;break;case 4:target=userStatsText;break;default:target=eventText;break;}final View section=target;scroll.post(()->{int[] scrollPos=new int[2];int[] targetPos=new int[2];scroll.getLocationOnScreen(scrollPos);section.getLocationOnScreen(targetPos);int y=scroll.getScrollY()+targetPos[1]-scrollPos[1]-dp(90);scroll.smoothScrollTo(0,Math.max(0,y));});}
    void refreshAll(boolean manual){if(manual)updateTime.setText("正在刷新全部数据…");checkNow();loadResources();loadTraffic();loadBackups();loadUsers();showEvents();}
    void checkNow(){new Thread(()->{String result;int code=-1;try{HttpURLConnection c=(HttpURLConnection)new URL("https://121.37.133.217/health").openConnection();c.setConnectTimeout(8000);c.setReadTimeout(8000);code=c.getResponseCode();result=code==200?"服务运行正常":"HTTP "+code;c.disconnect();}catch(Exception e){result="连接失败："+e.getClass().getSimpleName();}
        final String r=result;final int h=code;runOnUiThread(()->{serverState.setText((h==200?"●  ":"●  ")+r);serverState.setTextColor(h==200?0xff75e2b2:0xffff9b9b);updateTime.setText("最近更新："+new SimpleDateFormat("MM-dd HH:mm:ss",Locale.getDefault()).format(new Date()));});}).start();}

    String request(String path)throws Exception{HttpURLConnection c=(HttpURLConnection)new URL("https://121.37.133.217"+path).openConnection();try{c.setRequestMethod("GET");c.setConnectTimeout(10000);c.setReadTimeout(10000);c.setRequestProperty("X-Monitor-Token",TOKEN);int sc=c.getResponseCode();InputStream is=sc>=200&&sc<300?c.getInputStream():c.getErrorStream();ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n;while((n=is.read(buf))!=-1)out.write(buf,0,n);String body=new String(out.toByteArray(),StandardCharsets.UTF_8);if(sc!=200)throw new Exception("HTTP "+sc+" "+body);return body;}finally{c.disconnect();}}
    void loadResources(){new Thread(()->{String result;JSONObject data=null;try{data=new JSONObject(request("/monitor/resources"));if(!data.optBoolean("success"))throw new Exception(data.optString("error","读取失败"));JSONObject m=data.getJSONObject("memory"),d=data.getJSONObject("disk");long up=data.optLong("uptimeSeconds",0);result="内存 "+formatBytes(m.optLong("usedBytes"))+" / "+formatBytes(m.optLong("totalBytes"))+"   ·   磁盘剩余 "+formatBytes(d.optLong("freeBytes"))+"\n服务器运行 "+(up/86400)+" 天 "+((up%86400)/3600)+" 小时";}catch(Exception e){result="资源数据暂不可用："+e.getMessage();}
        final String r=result;final JSONObject x=data;runOnUiThread(()->{resourceText.setText(r);if(x!=null){try{JSONObject m=x.getJSONObject("memory"),d=x.getJSONObject("disk");int cpu=(int)Math.round(x.optDouble("cpuPercent",0)),mp=(int)Math.round(m.optDouble("usedPercent",0)),dp=(int)Math.round(d.optDouble("usedPercent",0));cpuValue.setText(cpu+"%");memValue.setText(mp+"%");diskValue.setText(dp+"%");cpuBar.setProgress(cpu);memBar.setProgress(mp);diskBar.setProgress(dp);}catch(Exception ignored){}}});}).start();}
    void loadTraffic(){new Thread(()->{String result;JSONObject data=null;try{data=new JSONObject(request("/monitor/traffic"));if(!data.optBoolean("success"))throw new Exception("读取失败");JSONObject bill=data.optJSONObject("billing");result="今日  ↓ "+formatBytes(data.optLong("dayRxBytesObserved"))+"    ↑ "+formatBytes(data.optLong("dayTxBytesObserved"))+"\n本月  ↓ "+formatBytes(data.optLong("monthRxBytesObserved"))+"    ↑ "+formatBytes(data.optLong("monthTxBytesObserved"))+"\n网卡累计  ↓ "+formatBytes(data.optLong("interfaceRxBytesSinceBoot"))+"    ↑ "+formatBytes(data.optLong("interfaceTxBytesSinceBoot"))+"\n\n华为云账单："+(bill!=null&&bill.optBoolean("available")?"已连接":bill==null?"暂不可用":bill.optString("message","尚未配置授权"));}catch(Exception e){result="流量数据暂不可用："+e.getMessage();}
        final String r=result;final JSONObject x=data;runOnUiThread(()->{trafficText.setText(r);if(x!=null){if(downloadSpeed!=null)downloadSpeed.setText(formatBytes((long)x.optDouble("rxBytesPerSecond",0))+"/秒");if(uploadSpeed!=null)uploadSpeed.setText(formatBytes((long)x.optDouble("txBytesPerSecond",0))+"/秒");JSONObject b=x.optJSONObject("billing");billingValue.setText(b!=null&&b.optBoolean("available")?b.toString():b==null?"账单数据暂不可用":b.optString("message","尚未配置华为云账单 API 授权"));}else{if(downloadSpeed!=null)downloadSpeed.setText("--");if(uploadSpeed!=null)uploadSpeed.setText("--");}});}).start();}
    void loadBackups(){new Thread(()->{String result;try{JSONObject data=new JSONObject(request("/monitor/backups"));if(!data.optBoolean("success"))throw new Exception("读取失败");JSONArray arr=data.optJSONArray("backups");StringBuilder b=new StringBuilder("共 "+data.optInt("total",arr==null?0:arr.length())+" 条备份记录");if(arr==null||arr.length()==0)b.append("\n暂无云端备份");else for(int i=0;i<Math.min(arr.length(),5);i++){JSONObject it=arr.getJSONObject(i);b.append("\n\n✓  ").append(it.optString("name","未命名备份")).append("\n    ").append(formatDate(it.optString("createdAt","时间未知")));}result=b.toString();}catch(Exception e){result="备份列表暂不可用："+e.getMessage();}
        final String r=result;runOnUiThread(()->backupText.setText(r));}).start();}

    String formatDate(String s){try{java.text.SimpleDateFormat in=new java.text.SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX",Locale.getDefault());java.util.Date d=in.parse(s);return new java.text.SimpleDateFormat("yyyy-MM-dd HH:mm:ss",Locale.getDefault()).format(d);}catch(Exception e){return s.replace("T"," ").replace("+08:00","");}}
    String formatBytes(long n){if(n<1024)return n+" B";double v=n/1024.0;String[] u={"KB","MB","GB","TB"};int i=0;while(v>=1024&&i<u.length-1){v/=1024;i++;}return String.format(Locale.getDefault(),"%.1f %s",v,u[i]);}
    void chooseExpiry(){Calendar c=Calendar.getInstance();long saved=getPreferences(0).getLong("expiry_date",0);if(saved>0)c.setTimeInMillis(saved);DatePickerDialog d=new DatePickerDialog(this,(v,y,m,day)->{Calendar x=Calendar.getInstance();x.set(y,m,day,23,59,0);getPreferences(0).edit().putLong("expiry_date",x.getTimeInMillis()).apply();updateExpiry();},c.get(Calendar.YEAR),c.get(Calendar.MONTH),c.get(Calendar.DAY_OF_MONTH));d.setTitle("设置云服务器到期日期");d.show();}
    void updateExpiry(){long t=getPreferences(0).getLong("expiry_date",0);if(t==0){expiryText.setText("尚未设置服务器到期日期");return;}long days=(t-System.currentTimeMillis())/86400000L;String date=new SimpleDateFormat("yyyy-MM-dd",Locale.getDefault()).format(new Date(t));expiryText.setText(days>=0?"到期日期  "+date+"\n剩余 "+days+" 天":"到期日期  "+date+"\n已过期 "+(-days)+" 天");}
    void showEvents(){if(eventText!=null)eventText.setText(getSharedPreferences(PREF,0).getString("history","暂无异常记录"));}
    void showFullEvents(){new android.app.AlertDialog.Builder(this).setTitle("异常与恢复记录").setMessage(getSharedPreferences(PREF,0).getString("history","暂无异常记录")).setPositiveButton("关闭",null).show();}
    void showSettings(){String[] options={"立即刷新全部数据","通知权限设置","设置服务器到期日期","关于监控器"};new android.app.AlertDialog.Builder(this).setTitle("监控器设置").setItems(options,(d,w)->{if(w==0)refreshAll(true);else if(w==1)openNotificationSettings();else if(w==2)chooseExpiry();else new android.app.AlertDialog.Builder(this).setTitle("华为云备份监控").setMessage("考勤助手运维监控\n自动刷新：前台每 60 秒\n后台检测：系统调度，约 15 分钟一次").setPositiveButton("知道了",null).show();}).show();}
    void showBillingInfo(){new android.app.AlertDialog.Builder(this).setTitle("华为云计费流量授权").setMessage("当前已显示服务器网卡实际流量。华为云账单流量需要在服务器端配置华为云费用中心只读 API 授权后才能显示。请勿把 AK/SK 填入 APK 或发送到聊天中。授权配置完成后，监控器会自动读取账单数据。").setPositiveButton("知道了",null).show();}
    void openNotificationSettings(){try{android.content.Intent i=new android.content.Intent("android.settings.APP_NOTIFICATION_SETTINGS");i.putExtra("android.provider.extra.APP_PACKAGE",getPackageName());startActivity(i);}catch(Exception e){toast("请在系统设置中允许通知");}}
    void createChannel(){if(Build.VERSION.SDK_INT>=26){NotificationChannel c=new NotificationChannel("cloud_alerts","云服务异常提醒",NotificationManager.IMPORTANCE_HIGH);c.setDescription("服务器离线和恢复通知");getSystemService(NotificationManager.class).createNotificationChannel(c);}}
    void toast(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
    LinearLayout card(){LinearLayout c=new LinearLayout(this);c.setOrientation(LinearLayout.VERTICAL);c.setPadding(dp(15),dp(14),dp(15),dp(14));c.setBackground(round(WHITE,18));return c;}
    LinearLayout cardInner(){LinearLayout c=card();c.setPadding(dp(12),dp(12),dp(12),dp(12));c.setBackground(round(0xfff4f7fc,14));return c;}
    void sectionTitle(LinearLayout c,String title,String en){LinearLayout row=new LinearLayout(this);row.setGravity(Gravity.CENTER_VERTICAL);TextView t=text(title,16,INK,true);row.addView(t,new LinearLayout.LayoutParams(0,-2,1));row.addView(text(en,9,0xff9aa9bd,true));LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.bottomMargin=dp(12);c.addView(row,p);}
    TextView text(String s,int size,int color,boolean bold){TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(color);if(bold)t.setTypeface(Typeface.DEFAULT,Typeface.BOLD);return t;}
    GradientDrawable round(int color,int radius){GradientDrawable d=new GradientDrawable();d.setColor(color);d.setCornerRadius(dp(radius));return d;}
    int dp(float n){return (int)(n*getResources().getDisplayMetrics().density+0.5f);}
    LinearLayout.LayoutParams sectionMargin(){LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.topMargin=dp(12);return p;}
    Button smallButton(String s,int bg,int fg){Button b=new Button(this);b.setText(s);b.setTextSize(12);b.setTextColor(fg);b.setAllCaps(false);b.setBackground(round(bg,12));b.setPadding(dp(8),0,dp(8),0);return b;}
    Button action(String s,int bg,int fg){return smallButton(s,bg,fg);}
    Button navButton(String s,boolean selected){Button b=smallButton(s,selected?0xffe9f1ff:WHITE,selected?BLUE:MUTED);b.setTextSize(11);return b;}
    @Override protected void onResume(){super.onResume();if(serverState!=null){refreshAll(false);handler.removeCallbacks(autoRefresh);handler.postDelayed(autoRefresh,60000);}}
    @Override protected void onPause(){super.onPause();handler.removeCallbacks(autoRefresh);}
}
