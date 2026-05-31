package com.palliative.app;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onBackPressed() {
        if (getBridge() != null && getBridge().getWebView() != null) {
            String url = getBridge().getWebView().getUrl();
            boolean isRoot = false;
            if (url != null) {
                isRoot = url.endsWith("dashboard_v4.html") 
                      || url.endsWith("doctor_dashboard.html") 
                      || url.endsWith("assigned_doctor_dashboard.html")
                      || url.endsWith("index.html");
            }
            
            if (isRoot) {
                super.onBackPressed();
            } else if (getBridge().getWebView().canGoBack()) {
                getBridge().getWebView().goBack();
            } else {
                super.onBackPressed();
            }
        } else {
            super.onBackPressed();
        }
    }
}
