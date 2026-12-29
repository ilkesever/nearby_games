import 'dart:async';

import 'package:flutter/material.dart';
import 'package:in_app_review/in_app_review.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:url_launcher/url_launcher.dart';

import '../l10n/game_framework_localizations.dart';
import '../usage.dart';

final Uri _instagram = Uri.parse('https://www.instagram.com/nearbygames.app/');

/// Opens our Instagram page in the Instagram app or the browser. The game itself
/// never goes online. Returns false if nothing on the device could open it.
Future<bool> openInstagram() => _open(_instagram);

Future<bool> _open(Uri page) async {
  try {
    return await launchUrl(page, mode: LaunchMode.externalApplication);
  } catch (_) {
    return false;
  }
}

/// Quiet, permanent link for the home screen.
class FollowLink extends StatelessWidget {
  final Color? color;

  const FollowLink({super.key, this.color});

  @override
  Widget build(BuildContext context) {
    return TextButton.icon(
      onPressed: () async {
        Usage.log('follow_link');
        if (await openInstagram()) await AfterGame.markFollowed();
      },
      icon: const Icon(Icons.extension_outlined, size: 18),
      label: Text(
        GameFrameworkLocalizations.of(context).followLink,
        textAlign: TextAlign.center,
      ),
      style: TextButton.styleFrom(foregroundColor: color),
    );
  }
}

/// Quiet, permanent link to the store page where a review can be written.
///
/// Unlike the system prompt, which Apple shows at most three times a year, this
/// always works.
class RateLink extends StatelessWidget {
  final String appStoreId;
  final String playStoreId;
  final Color? color;

  const RateLink({
    super.key,
    required this.appStoreId,
    required this.playStoreId,
    this.color,
  });

  @override
  Widget build(BuildContext context) {
    final page = Theme.of(context).platform == TargetPlatform.android
        ? 'https://play.google.com/store/apps/details?id=$playStoreId'
        : 'https://apps.apple.com/app/id$appStoreId?action=write-review';
    return TextButton.icon(
      onPressed: () async {
        Usage.log('rate_link');
        if (await _open(Uri.parse(page))) await AfterGame.markRated();
      },
      icon: const Icon(Icons.star_outline, size: 18),
      label: Text(
        GameFrameworkLocalizations.of(context).rateLink,
        textAlign: TextAlign.center,
      ),
      style: TextButton.styleFrom(foregroundColor: color),
    );
  }
}

/// Decides what to ask for after a game: a rating, a follow on Instagram, or
/// nothing. Built for players who may only ever play once.
///
/// Rating: when a game is finished, from the very first one, then every 30 days.
/// The system limits how often its prompt really appears (three times a year on
/// iOS). Players who give up halfway are not asked to rate.
///
/// Instagram: when a game is finished, or on the way back to the home screen
/// even if it was not (see [GameRouteObserver]). Every three days until the
/// player opens the page, and never within ten minutes of the rating prompt.
class AfterGame {
  static const _lastRatingKey = 'rating_last_review_ms';
  static const _ratedKey = 'rating_opened';
  static const _lastInviteKey = 'follow_last_shown_ms';
  static const _followedKey = 'follow_opened';

  static const Duration ratingPause = Duration(days: 30);
  static const Duration invitePause = Duration(days: 3);
  static const Duration inviteAfterRating = Duration(minutes: 10);

  /// Leaves the final position visible before anything covers it.
  static const Duration delay = Duration(seconds: 2);

  static Future<void> markRated() => _set(_ratedKey);

  static Future<void> markFollowed() => _set(_followedKey);

  static Future<void> _set(String key) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(key, true);
  }

  static bool _rested(SharedPreferences prefs, String key, Duration pause) {
    final last = prefs.getInt(key);
    return last == null ||
        DateTime.now().millisecondsSinceEpoch - last >= pause.inMilliseconds;
  }

  /// Call once per finished game. [stillOver] is asked after [delay], in case a
  /// new game has already begun.
  static Future<void> onGameCompleted(
    BuildContext context, {
    bool Function()? stillOver,
  }) async {
    Usage.gameFinished();
    await Future<void>.delayed(delay);
    if (!context.mounted || !_isOnTop(context)) return;
    if (!(stillOver?.call() ?? true)) return;

    final prefs = await SharedPreferences.getInstance();
    if (!(prefs.getBool(_ratedKey) ?? false) &&
        _rested(prefs, _lastRatingKey, ratingPause) &&
        await _askForRating()) {
      await prefs.setInt(_lastRatingKey, DateTime.now().millisecondsSinceEpoch);
      Usage.log('rate_asked');
      return;
    }
    if (context.mounted) await _invite(context);
  }

  static Future<void> _invite(BuildContext context) async {
    final prefs = await SharedPreferences.getInstance();
    if ((prefs.getBool(_followedKey) ?? false) ||
        !_rested(prefs, _lastInviteKey, invitePause) ||
        !_rested(prefs, _lastRatingKey, inviteAfterRating)) {
      return;
    }
    if (!context.mounted || !_isOnTop(context)) return;
    await prefs.setInt(_lastInviteKey, DateTime.now().millisecondsSinceEpoch);
    if (!context.mounted) return;
    Usage.log('invite_shown');
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (_) => const _InviteSheet(),
    );
  }

  /// False once the player has moved on to another screen or opened a dialog.
  static bool _isOnTop(BuildContext context) =>
      ModalRoute.of(context)?.isCurrent ?? false;

  static Future<bool> _askForRating() async {
    try {
      if (!await InAppReview.instance.isAvailable()) return false;
      await InAppReview.instance.requestReview();
      return true;
    } catch (_) {
      return false;
    }
  }
}

/// Invites players who leave a game, finished or not, once they are back on the
/// home screen. Add it to `navigatorObservers` and push games with [settings].
class GameRouteObserver extends NavigatorObserver {
  static const RouteSettings settings = RouteSettings(name: 'game');

  /// For a game against another phone.
  static const RouteSettings nearby = RouteSettings(
    name: 'game',
    arguments: 'nearby',
  );

  /// Someone who only had a quick look is not asked whether they like the game.
  static const Duration minPlay = Duration(minutes: 1);

  Timer? _timer;
  bool _played = false;

  void _begin(Route<dynamic>? route) {
    if (route?.settings.name != settings.name) return;
    _played = false;
    _timer?.cancel();
    _timer = Timer(minPlay, () => _played = true);
    Usage.gameStarted(route?.settings.arguments == 'nearby' ? 'nearby' : 'local');
  }

  @override
  void didPush(Route<dynamic> route, Route<dynamic>? previousRoute) =>
      _begin(route);

  @override
  void didReplace({Route<dynamic>? newRoute, Route<dynamic>? oldRoute}) =>
      _begin(newRoute);

  @override
  void didPop(Route<dynamic> route, Route<dynamic>? previousRoute) {
    if (route.settings.name != settings.name) return;
    Usage.gameLeft();
    _timer?.cancel();
    if (!_played || route is! TransitionRoute) return;
    // Waits until the home screen has slid into place.
    route.completed.then((_) {
      final home = previousRoute is ModalRoute
          ? previousRoute.subtreeContext
          : null;
      if (home != null && home.mounted) AfterGame._invite(home);
    });
  }
}

class _InviteSheet extends StatelessWidget {
  const _InviteSheet();

  @override
  Widget build(BuildContext context) {
    final l10n = GameFrameworkLocalizations.of(context);
    return SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(24, 0, 24, 16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              l10n.followTitle,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                fontWeight: FontWeight.bold,
                color: Colors.brown[800],
              ),
            ),
            const SizedBox(height: 8),
            Text(
              l10n.followBody,
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 16, color: Colors.grey[700]),
            ),
            const SizedBox(height: 20),
            FilledButton(
              onPressed: () async {
                Navigator.pop(context);
                Usage.log('invite_opened');
                if (await openInstagram()) await AfterGame.markFollowed();
              },
              style: FilledButton.styleFrom(
                backgroundColor: Colors.brown[700],
                foregroundColor: Colors.white,
                minimumSize: const Size.fromHeight(52),
              ),
              child: Text(l10n.followButton, textAlign: TextAlign.center),
            ),
            const SizedBox(height: 4),
            TextButton(
              onPressed: () => Navigator.pop(context),
              style: TextButton.styleFrom(foregroundColor: Colors.brown[700]),
              child: Text(l10n.followLater),
            ),
          ],
        ),
      ),
    );
  }
}
