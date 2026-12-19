package com.cc6.adbfix;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Color;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.io.File;
import java.io.FileOutputStream;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.NetworkInterface;
import java.net.Socket;
import java.util.Enumeration;

public class MainActivity extends Activity {
    private TextView status;
    private long reqTime = 0;
    private final Handler h = new Handler(Looper.getMainLooper());

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.parseColor("#101418"));
        root.setPadding(40, 22, 40, 16);
        root.setGravity(Gravity.CENTER_HORIZONTAL);

        TextView title = new TextView(this);
        title.setText("ADB 急救 · 小猫开关");
        title.setTextColor(Color.WHITE);
        title.setTextSize(28);
        title.setGravity(Gravity.CENTER);
        root.addView(title);

        status = new TextView(this);
        status.setText("正在检测 ADB ...");
        status.setTextColor(Color.parseColor("#7CFFB2"));
        status.setTextSize(19);
        status.setGravity(Gravity.CENTER);
        status.setPadding(0, 8, 0, 8);
        root.addView(status);

        Button btn = new Button(this);
        btn.setText("一键开启 / 修复 ADB");
        btn.setTextSize(21);
        btn.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                trigger(true);
            }
        });
        LinearLayout.LayoutParams lp1 = new LinearLayout.LayoutParams(620, 76);
        lp1.topMargin = 6;
        root.addView(btn, lp1);

        Button open = new Button(this);
        open.setText("打开小猫（小智）");
        open.setTextSize(21);
        open.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                Intent it = getPackageManager().getLaunchIntentForPackage("cn.workbuddy.ldyb5app");
                if (it != null) {
                    it.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    startActivity(it);
                } else {
                    status.setTextColor(Color.parseColor("#FF8A80"));
                    status.setText("没找到小猫应用 cn.workbuddy.ldyb5app");
                }
            }
        });
        LinearLayout.LayoutParams lp2 = new LinearLayout.LayoutParams(620, 76);
        lp2.topMargin = 8;
        root.addView(open, lp2);

        Button quit = new Button(this);
        quit.setText("退出（回到桌面）");
        quit.setTextSize(21);
        quit.setOnClickListener(new View.OnClickListener() {
            public void onClick(View v) {
                finish();
            }
        });
        LinearLayout.LayoutParams lp3 = new LinearLayout.LayoutParams(620, 64);
        lp3.topMargin = 8;
        root.addView(quit, lp3);

        TextView tip = new TextView(this);
        tip.setText("点开本页会自动检测/开启 ADB；按 Home 或点“退出”返回桌面后小猫自动退出，原厂语音恢复。");
        tip.setTextColor(Color.parseColor("#9AA7B2"));
        tip.setTextSize(14);
        tip.setGravity(Gravity.CENTER);
        tip.setPadding(0, 8, 0, 0);
        root.addView(tip);

        setContentView(root);
    }

    @Override
    protected void onResume() {
        super.onResume();
        trigger(false);
    }

    private String ip() {
        try {
            Enumeration<NetworkInterface> nis = NetworkInterface.getNetworkInterfaces();
            while (nis != null && nis.hasMoreElements()) {
                NetworkInterface ni = nis.nextElement();
                if (ni == null || !ni.isUp() || ni.isLoopback()) continue;
                if (ni.getName() == null || !ni.getName().startsWith("wlan")) continue;
                Enumeration<InetAddress> addrs = ni.getInetAddresses();
                while (addrs.hasMoreElements()) {
                    InetAddress a = addrs.nextElement();
                    if (a instanceof Inet4Address) return a.getHostAddress();
                }
            }
        } catch (Throwable t) {
        }
        return "未知";
    }

    private boolean portOpen() {
        Socket s = null;
        try {
            s = new Socket();
            s.connect(new InetSocketAddress("127.0.0.1", 5555), 700);
            return true;
        } catch (Throwable t) {
            return false;
        } finally {
            try {
                if (s != null) s.close();
            } catch (Throwable t) {
            }
        }
    }

    private void showOk() {
        status.setTextColor(Color.parseColor("#7CFFB2"));
        status.setText("ADB 已开启    IP: " + ip() + "  端口: 5555\nadb connect " + ip() + ":5555");
    }

    private void trigger(boolean manual) {
        reqTime = System.currentTimeMillis();
        try {
            File f = new File("/sdcard/.cc6_adb_fix.req");
            FileOutputStream fo = new FileOutputStream(f, false);
            fo.write(String.valueOf(reqTime).getBytes());
            fo.close();
        } catch (Throwable t) {
        }
        status.setTextColor(Color.parseColor("#FFD180"));
        status.setText("正在重启 / 开启 ADB ...");
        h.postDelayed(new Runnable() {
            public void run() {
                check(0);
            }
        }, 1800);
    }

    private void check(final int tries) {
        File res = new File("/sdcard/.cc6_adb_fix.result");
        boolean ok = res.exists() && res.lastModified() >= reqTime - 4000;
        if (ok) {
            showOk();
        } else if (tries < 4) {
            h.postDelayed(new Runnable() {
                public void run() {
                    check(tries + 1);
                }
            }, 1500);
        } else {
            status.setTextColor(Color.parseColor("#FF8A80"));
            status.setText("ADB 还未确认成功，请再点一次按钮\nIP: " + ip() + "   端口: 5555");
        }
    }
}
