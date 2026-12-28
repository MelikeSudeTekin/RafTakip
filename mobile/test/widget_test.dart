import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:raftakip_mobile/app.dart';
import 'package:raftakip_mobile/features/auth/data/auth_repository_impl.dart';
import 'package:raftakip_mobile/features/auth/domain/auth_models.dart';
import 'package:raftakip_mobile/features/auth/domain/auth_repository.dart';

class _WidgetFakeAuthRepository implements AuthRepository {
  AuthUser? restoredUser;
  AuthUser? loginUser;

  @override
  Future<AuthUser> login({
    required String username,
    required String password,
  }) async {
    return loginUser!;
  }

  @override
  Future<AuthUser?> restoreSession() async => restoredUser;

  @override
  Future<void> logout() async {}
}

void main() {
  testWidgets('validates empty credentials and allows login & logout', (
    WidgetTester tester,
  ) async {
    final fakeRepo = _WidgetFakeAuthRepository()
      ..loginUser = const AuthUser(
        id: 1,
        username: 'personel1',
        email: '',
        firstName: 'Ali',
        lastName: 'Kaya',
        role: 'STAFF',
        store: StoreSummary(
          id: 1,
          code: 'IST-01',
          name: 'Merkez Şube',
          timezone: 'Europe/Istanbul',
          warningDays: 7,
          criticalDays: 3,
          isActive: true,
        ),
        isActive: true,
      );

    await tester.pumpWidget(
      ProviderScope(
        overrides: [authRepositoryProvider.overrideWithValue(fakeRepo)],
        child: const RafTakipApp(),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('RafTakip'), findsOneWidget);
    expect(find.text('Giriş Yap'), findsOneWidget);

    await tester.tap(find.text('Giriş Yap'));
    await tester.pump();
    expect(find.text('Kullanıcı adı zorunludur.'), findsOneWidget);
    expect(find.text('Parola zorunludur.'), findsOneWidget);

    await tester.enterText(
      find.widgetWithText(TextFormField, 'Kullanıcı Adı'),
      'personel1',
    );
    await tester.enterText(
      find.widgetWithText(TextFormField, 'Parola'),
      'SuperSecret123',
    );
    await tester.tap(find.text('Giriş Yap'));
    await tester.pumpAndSettle();

    expect(find.text('Hoş geldiniz, Ali Kaya'), findsOneWidget);
    expect(find.text('Mağaza: Merkez Şube'), findsOneWidget);

    await tester.tap(find.byTooltip('Çıkış Yap'));
    await tester.pumpAndSettle();

    expect(find.text('Giriş Yap'), findsOneWidget);
  });
}
