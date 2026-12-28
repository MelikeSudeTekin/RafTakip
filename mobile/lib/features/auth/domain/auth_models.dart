class StoreSummary {
  const StoreSummary({
    required this.id,
    required this.code,
    required this.name,
    required this.timezone,
    required this.warningDays,
    required this.criticalDays,
    required this.isActive,
  });

  final int id;
  final String code;
  final String name;
  final String timezone;
  final int warningDays;
  final int criticalDays;
  final bool isActive;

  factory StoreSummary.fromJson(Map<String, dynamic> json) {
    return StoreSummary(
      id: (json['id'] as num).toInt(),
      code: json['code'] as String? ?? '',
      name: json['name'] as String? ?? '',
      timezone: json['timezone'] as String? ?? 'Europe/Istanbul',
      warningDays: (json['warning_days'] as num?)?.toInt() ?? 7,
      criticalDays: (json['critical_days'] as num?)?.toInt() ?? 3,
      isActive: json['is_active'] as bool? ?? true,
    );
  }
}

class AuthUser {
  const AuthUser({
    required this.id,
    required this.username,
    required this.email,
    required this.firstName,
    required this.lastName,
    required this.role,
    required this.store,
    required this.isActive,
  });

  final int id;
  final String username;
  final String email;
  final String firstName;
  final String lastName;
  final String role;
  final StoreSummary? store;
  final bool isActive;

  String get displayName {
    final fullName = '$firstName $lastName'.trim();
    return fullName.isNotEmpty ? fullName : username;
  }

  String get roleLabel {
    return switch (role) {
      'ADMIN' => 'Yönetici',
      'MANAGER' => 'Mağaza Müdürü',
      'STAFF' => 'Personel',
      _ => role,
    };
  }

  factory AuthUser.fromJson(Map<String, dynamic> json) {
    final storeJson = json['store'];
    return AuthUser(
      id: (json['id'] as num).toInt(),
      username: json['username'] as String? ?? '',
      email: json['email'] as String? ?? '',
      firstName: json['first_name'] as String? ?? '',
      lastName: json['last_name'] as String? ?? '',
      role: json['role'] as String? ?? 'STAFF',
      store: storeJson is Map<String, dynamic>
          ? StoreSummary.fromJson(storeJson)
          : null,
      isActive: json['is_active'] as bool? ?? true,
    );
  }
}

class AuthTokens {
  const AuthTokens({required this.access, required this.refresh});

  final String access;
  final String refresh;
}

class LoginResult {
  const LoginResult({required this.tokens, required this.user});

  final AuthTokens tokens;
  final AuthUser user;
}
