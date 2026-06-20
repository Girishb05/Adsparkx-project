# Mobile SDK and Push Notification Troubleshooting

Product: CloudNova Platform
Category: API / Developer Tools
Last Updated: 2026-03-22

## Section 1: Supported Platforms

The CloudNova Mobile SDK supports iOS 15+ (Swift/Objective-C) and
Android API level 26+ (Kotlin/Java). React Native and Flutter wrappers
are available as separate packages built on top of the native SDKs.

## Section 2: Push Notification Setup

### iOS (APNs)
1. Upload your APNs authentication key (.p8 file) in Settings >
   Integrations > Push Notifications > iOS.
2. Ensure the bundle identifier registered in CloudNova exactly matches
   your app's bundle ID in Xcode, including any environment suffixes.
3. Test certificates and production certificates are separate; sandbox
   push notifications will silently fail if a production key is used
   against a development-signed app build, and vice versa.

### Android (FCM)
1. Upload your Firebase service account JSON in Settings > Integrations
   > Push Notifications > Android.
2. Confirm the Firebase project ID matches between your app's
   google-services.json and the CloudNova configuration.

## Section 3: Common Delivery Failures

- **Device token not registered:** Tokens must be registered via the
  SDK's `registerDevice()` call after the OS grants notification
  permission. Tokens expire if the app is uninstalled and reinstalled,
  generating a new token that must be re-registered.
- **Payload size exceeded:** APNs caps payloads at 4KB, FCM at 4KB for
  the data payload. Large custom payloads are rejected; keep custom data
  minimal and fetch full content via API call after the notification
  is received.
- **Silent push throttling:** iOS throttles silent (background) push
  notifications more aggressively than user-visible alerts. Don't rely
  on silent push for time-critical updates.

## Section 4: SDK Crash Reporting

The SDK includes opt-in crash reporting (enabled via
`CloudNova.configure(crashReporting: true)`). Crash reports are
available in Dashboard > Mobile > Crash Reports within 5-10 minutes of
the event, including stack trace, device model, and OS version. This is
the fastest way to diagnose SDK-related crashes; always check here
before assuming a CloudNova backend issue.

## Section 5: Version Compatibility

SDK major versions are supported for 18 months after the next major
version's release. Check Dashboard > Mobile > SDK Versions for your
app's currently reported SDK version and whether it is approaching
end-of-support. Apps running SDK versions past end-of-support may
experience degraded service as backend compatibility shims are removed.
