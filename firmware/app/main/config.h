// Settings of the practical test. WiFi name/password are in secrets.h (not in Git).
#pragma once

#define SHELLY_URL          "http://192.168.178.83/rpc/Switch.GetStatus?id=0"   // Shelly Plug, local, cloud off (N8a)
// second Shelly directly in front of the freezer: ground truth for the motor load (E14, E22); "" = not used
#define SHELLY2_URL         "http://192.168.178.87/rpc/Switch.GetStatus?id=0"
#define POLL_PERIOD_MS      1000      // ask the Shelly every second (E8: it updates about once per second)
#define GRID_S              8         // 8-s grid, same as REFIT preprocessing (E7)
#define MAX_FILL_BINS       15        // fill gaps up to 2 min with the last value, same as training (E6)
#define MIN_JUMP_W          15.0f     // minimum jump, same as training (E20)
#define POINTS_AFTER        2         // wait 2 grid points after the jump (E12, N1)
#define CONF_THRESHOLD      0.55f     // below: "unknown" (E40, chosen on validation; practical test ran with 0)
#define ANOMALY_THRESHOLD   0.91f     // task 2: hint from this score on (E43, chosen on validation; INT8 step 233/256 = 0.9102)
#define NTP_SERVER_LOCAL    "fritz.box"      // router as time server, stays in the local network
#define NTP_SERVER_FALLBACK "pool.ntp.org"
#define TIMEZONE            "CET-1CEST,M3.5.0,M10.5.0/3"    // Berlin
