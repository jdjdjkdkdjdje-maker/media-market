import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

class ApiException implements Exception {
  ApiException(this.message, {this.statusCode});
  final String message;
  final int? statusCode;
  @override
  String toString() => message;
}

class Api {
  Api._();
  static final Api instance = Api._();
  static const baseUrl = String.fromEnvironment('API_BASE_URL', defaultValue: 'https://media-market-qjky.onrender.com');
  static const _secureStorage = FlutterSecureStorage();
  String? _token;
  String? get token => _token;
  bool get signedIn => _token != null;

  Future<void> restore() async {
    _token = await _secureStorage.read(key: 'access_token');
  }

  Future<void> saveToken(String token) async {
    _token = token;
    await _secureStorage.write(key: 'access_token', value: token);
  }

  Future<void> clearToken() async {
    _token = null;
    await _secureStorage.delete(key: 'access_token');
  }

  Future<Map<String, dynamic>> request(String method, String path,
      {Map<String, dynamic>? body, Map<String, String>? query}) async {
    late final Uri uri;
    try {
      final baseUri = Uri.parse(baseUrl);
      final normalizedPath = path.startsWith('/') ? path : '/$path';
      final basePath = baseUri.path.replaceFirst(RegExp(r'/$'), '');
      final hasApiPrefix = basePath == '/api' || basePath.endsWith('/api');
      final requestPath = hasApiPrefix ? '$basePath$normalizedPath' : '$basePath/api$normalizedPath';
      uri = baseUri.replace(path: requestPath, queryParameters: query);
      final localHost = const {'localhost', '127.0.0.1', '10.0.2.2'}.contains(uri.host.toLowerCase());
      final secureOrigin = uri.scheme == 'https' || (uri.scheme == 'http' && localHost);
      if (!secureOrigin || uri.host.isEmpty) {
        throw const FormatException('API URL must use HTTPS and include a host (HTTP is allowed only for local development)');
      }
    } on FormatException {
      throw ApiException('API manzil noto‘g‘ri: $baseUrl. HTTPS server manzilini tekshiring.');
    }
    final headers = <String, String>{'Accept': 'application/json'};
    if (body != null) headers['Content-Type'] = 'application/json';
    if (_token != null) headers['Authorization'] = 'Bearer $_token';
    late http.Response response;
    try {
      switch (method) {
        case 'POST':
          response = await http.post(uri, headers: headers, body: body == null ? null : jsonEncode(body)).timeout(const Duration(seconds: 20));
          break;
        case 'PATCH':
          response = await http.patch(uri, headers: headers, body: body == null ? null : jsonEncode(body)).timeout(const Duration(seconds: 20));
          break;
        case 'DELETE':
          response = await http.delete(uri, headers: headers).timeout(const Duration(seconds: 20));
          break;
        default:
          response = await http.get(uri, headers: headers).timeout(const Duration(seconds: 20));
          break;
      }
    } catch (_) {
      throw ApiException('Serverga ulanib bo‘lmadi: $baseUrl. Internet, HTTPS va Render API manzilini tekshiring.');
    }
    Map<String, dynamic> decoded;
    try {
      final value = response.body.isEmpty ? <String, dynamic>{} : jsonDecode(response.body);
      if (value is Map<String, dynamic>) {
        decoded = value;
      } else {
        decoded = <String, dynamic>{};
      }
    } on FormatException {
      final status = response.statusCode;
      final message = status < 200 || status >= 300
          ? 'Server kutilmagan formatda javob berdi (HTTP $status). API manzilini tekshiring.'
          : 'Server JSON javob qaytarmadi. API manzili yoki server holatini tekshiring.';
      throw ApiException(message, statusCode: status);
    }
    if (response.statusCode < 200 || response.statusCode >= 300) {
      final error = decoded['error']?.toString();
      final message = error == null || error.isEmpty
          ? 'Server xatosi (HTTP ${response.statusCode}). Qayta urinib ko‘ring.'
          : error;
      throw ApiException(message, statusCode: response.statusCode);
    }
    if (decoded.isEmpty && response.body.trim().isNotEmpty) {
      throw ApiException('Server javobi JSON obyekt ko‘rinishida emas. API manzilini tekshiring.', statusCode: response.statusCode);
    }
    return decoded;
  }

  Future<List<dynamic>> list(String path, {Map<String, String>? query}) async => (await request('GET', path, query: query))['items'] as List<dynamic>? ?? [];
  Future<Map<String, dynamic>> post(String path, Map<String, dynamic> body) => request('POST', path, body: body);
}
