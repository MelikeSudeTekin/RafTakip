# RafTakip Mobile

Flutter `3.50.3` / Dart `3.14.3` tabanlı mobil uygulama iskeleti.

## Yerel Kurulum
```bash
cd mobile
flutter pub get
flutter analyze
flutter test
```

## API Adresi Yapılandırması
Varsayılan olarak Android emülatörde `http://10.0.2.2:8000/api/v1`, diğer ortamlarda `http://127.0.0.1:8000/api/v1` kullanılır. Özel bir adres için:
```bash
flutter run --dart-define=API_BASE_URL=https://api.example.com/api/v1
```

## Kamera ve Barkod Tarama (Faz 13)
`mobile_scanner` paketi için platform klasörleri (`android/`, `ios/`) oluşturulduğunda:
- Android: `AndroidManifest.xml` içine `android.permission.CAMERA` izni eklenmelidir.
- iOS: `Info.plist` içine `NSCameraUsageDescription` açıklaması eklenmelidir.
- Kamera izni reddedildiğinde veya donanım hatasında uygulama manuel barkod girişi ile çalışmaya devam eder.
