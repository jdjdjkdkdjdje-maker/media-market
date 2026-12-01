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
  static const baseUrl = String.fromEnvironment('API_BASE_URL', defaultValue: 'https://media-market-api.onrender.com');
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
    final uri = Uri.parse('$baseUrl$path').replace(queryParameters: query);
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
      throw ApiException('Tarmoqqa ulanib bo‘lmadi. Internet va API manzilini tekshiring.');
    }
    final decoded = response.body.isEmpty ? <String, dynamic>{} : jsonDecode(response.body) as Map<String, dynamic>;
    if (response.statusCode < 200 || response.statusCode >= 300) {
      throw ApiException(decoded['error']?.toString() ?? 'Server xatosi', statusCode: response.statusCode);
    }
    return decoded;
  }

  Future<List<dynamic>> list(String path, {Map<String, String>? query}) async => (await request('GET', path, query: query))['items'] as List<dynamic>? ?? [];
  Future<Map<String, dynamic>> post(String path, Map<String, dynamic> body) => request('POST', path, body: body);
}
