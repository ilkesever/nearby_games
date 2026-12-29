import 'dart:async';

import 'package:firebase_analytics/firebase_analytics.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'game_session.dart';

/// Where usage events go. Replace this one class to change the service.
abstract class UsageBackend {
  /// Called only once collection is allowed. Throws if it is not possible.
  Future<void> start();
  Future<void> stop();
  Future<void> log(String name, Map<String, Object> details);
}

/// Google Analytics for Firebase, with everything for advertising switched off.
///
/// The native projects keep collection off until [start] is called. Events
/// recorded offline are sent later by the SDK, if that is within 72 hours.
class FirebaseUsage implements UsageBackend {
  @override
  Future<void> start() async {
    if (kIsWeb) throw UnsupportedError('phones only');
    if (Firebase.apps.isEmpty) await Firebase.initializeApp();
    final analytics = FirebaseAnalytics.instance;
    await analytics.setConsent(
      analyticsStorageConsentGranted: true,
      adStorageConsentGranted: false,
      adUserDataConsentGranted: false,
      adPersonalizationSignalsConsentGranted: false,
    );
    await analytics.setAnalyticsCollectionEnabled(true);
  }

  @override
  Future<void> stop() async {
    if (Firebase.apps.isEmpty) return;
    await FirebaseAnalytics.instance.setAnalyticsCollectionEnabled(false);
    await FirebaseAnalytics.instance.resetAnalyticsData();
  }

  @override
  Future<void> log(String name, Map<String, Object> details) =>
      FirebaseAnalytics.instance.logEvent(name: name, parameters: details);
}

/// Records how the apps are used: games, nearby connections and invitations.
///
/// Never record names, device names or error texts, which may contain them.
/// In Europe nothing is recorded, or even started, before the player agrees;
/// elsewhere the player can switch it off. A failure here never reaches the
/// game.
class Usage {
  static const _allowedKey = 'usage_allowed';
  static const _gamesKey = 'usage_games';

  /// EU, EEA, United Kingdom and Switzerland.
  static const _europe = {
    'AT', 'BE', 'BG', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR', 'DE', 'GR', //
    'HU', 'IE', 'IT', 'LV', 'LT', 'LU', 'MT', 'NL', 'PL', 'PT', 'RO', 'SK', //
    'SI', 'ES', 'SE', 'IS', 'LI', 'NO', 'GB', 'CH',
  };

  static UsageBackend _backend = FirebaseUsage();
  static bool Function() _mustAsk = _perhapsInEurope;
  static bool _on = false;

  static String? _mode;
  static final Stopwatch _played = Stopwatch();
  static AppLifecycleListener? _lifecycle;

  @visibleForTesting
  static void reset(UsageBackend backend, {required bool mustAsk}) {
    _backend = backend;
    _mustAsk = () => mustAsk;
    _on = false;
    _mode = null;
  }

  /// The language settings alone miss someone in Berlin with a US-English
  /// phone, so the time zone counts too. Rather asks once too often.
  static bool _perhapsInEurope() {
    final countries = PlatformDispatcher.instance.locales
        .map((locale) => locale.countryCode)
        .toSet();
    final winter = DateTime(DateTime.now().year).timeZoneOffset.inMinutes;
    return countries.contains(null) ||
        countries.any(_europe.contains) ||
        (winter >= -60 && winter <= 120);
  }

  /// Starts recording if that is allowed. Returns true if the player has to be
  /// asked first.
  static Future<bool> start() async {
    final prefs = await SharedPreferences.getInstance();
    final allowed = prefs.getBool(_allowedKey);
    if (allowed == null && _mustAsk()) return true;
    if (allowed ?? true) await _start();
    return false;
  }

  /// Remembers the player's choice and follows it at once.
  static Future<void> allow(bool allowed) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(_allowedKey, allowed);
    if (allowed) return _start();
    _on = false;
    await prefs.remove(_gamesKey);
    try {
      await _backend.stop();
    } catch (_) {}
  }

  static Future<void> _start() async {
    if (_on) return;
    try {
      await _backend.start();
      _on = true;
    } catch (_) {
      // For example a build without a Firebase project: records nothing.
    }
  }

  static Future<void> log(
    String name, [
    Map<String, Object> details = const {},
  ]) async {
    if (!_on) return;
    try {
      await _backend.log(name, details);
    } catch (_) {}
  }

  /// [mode] is 'local' or 'nearby'. A game still running counts as unfinished.
  static Future<void> gameStarted(String mode) async {
    _endGame(finished: false);
    _mode = mode;
    _played
      ..reset()
      ..start();
    // Time with the phone locked or in another app is not time played.
    _lifecycle ??= AppLifecycleListener(
      onHide: _played.stop,
      onShow: () {
        if (_mode != null) _played.start();
      },
    );
    if (!_on) return;
    final prefs = await SharedPreferences.getInstance();
    final number = (prefs.getInt(_gamesKey) ?? 0) + 1;
    await prefs.setInt(_gamesKey, number);
    await log('game_start', {'mode': mode, 'number': number});
  }

  static void gameFinished() => _endGame(finished: true);

  static void gameLeft() => _endGame(finished: false);

  static void _endGame({required bool finished}) {
    final mode = _mode;
    if (mode == null) return;
    _mode = null;
    _played.stop();
    log('game_end', {
      'mode': mode,
      'finished': finished ? 1 : 0,
      'seconds': _played.elapsed.inSeconds,
    });
  }

  /// Rematches and lost connections of a nearby game. Its first game is
  /// reported by the route observer, its end by `AfterGame`.
  static void follow(GameSession session) {
    session.statusStream.listen((status) {
      switch (status) {
        case GameSessionStatus.playing:
          gameStarted('nearby');
        case GameSessionStatus.disconnected when _mode != null:
          log('nearby_lost', {'seconds': _played.elapsed.inSeconds});
        default:
      }
    });
  }
}
