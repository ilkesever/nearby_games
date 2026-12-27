import 'package:flutter/material.dart';
import 'package:in_app_review/in_app_review.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:url_launcher/url_launcher.dart';

import '../l10n/game_framework_localizations.dart';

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

/// Decides what to ask for after a finished game: a rating, a follow on
/// Instagram, or nothing. Never both.
///
/// Rating: from the second game, then every 30 days. The system limits how often
/// its prompt really appears (three times a year on iOS), so asking more often
/// only wastes those chances on new players.
///
/// Instagram: from the third game, then after five more games and three days,
/// until the player opens the page.
class AfterGame {
  static const _gamesKey = 'rating_games_count';
  static const _lastRatingKey = 'rating_last_review_ms';
  static const _ratedKey = 'rating_opened';
  static const _lastInviteKey = 'follow_last_shown_ms';
  static const _lastInviteGameKey = 'follow_last_shown_game';
  static const _followedKey = 'follow_opened';

  static const int ratingFromGame = 2;
  static const Duration ratingPause = Duration(days: 30);
  static const int inviteFromGame = 3;
  static const int inviteEveryGames = 5;
  static const Duration invitePause = Duration(days: 3);

  /// Leaves the final position visible before anything covers it.
  static const Duration delay = Duration(seconds: 2);

  static Future<void> markRated() => _set(_ratedKey);

  static Future<void> markFollowed() => _set(_followedKey);

  static Future<void> _set(String key) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(key, true);
  }

  /// Call once per finished game. [stillOver] is asked after [delay], in case a
  /// new game has already begun.
  static Future<void> onGameCompleted(
    BuildContext context, {
    bool Function()? stillOver,
  }) async {
    final prefs = await SharedPreferences.getInstance();
    final games = (prefs.getInt(_gamesKey) ?? 0) + 1;
    await prefs.setInt(_gamesKey, games);
    final now = DateTime.now().millisecondsSinceEpoch;

    bool rested(String key, Duration pause) {
      final last = prefs.getInt(key);
      return last == null || now - last >= pause.inMilliseconds;
    }

    final rating =
        games >= ratingFromGame &&
        !(prefs.getBool(_ratedKey) ?? false) &&
        rested(_lastRatingKey, ratingPause);
    final lastInviteGame = prefs.getInt(_lastInviteGameKey);
    final invite =
        games >= inviteFromGame &&
        !(prefs.getBool(_followedKey) ?? false) &&
        (lastInviteGame == null ||
            games - lastInviteGame >= inviteEveryGames) &&
        rested(_lastInviteKey, invitePause);
    if (!rating && !invite) return;

    await Future<void>.delayed(delay);
    // Not over another screen or dialog the player has opened meanwhile.
    if (!context.mounted ||
        !(ModalRoute.of(context)?.isCurrent ?? false) ||
        !(stillOver?.call() ?? true)) {
      return;
    }

    if (rating && await _askForRating()) {
      await prefs.setInt(_lastRatingKey, now);
      return;
    }
    if (!invite) return;
    await prefs.setInt(_lastInviteGameKey, games);
    await prefs.setInt(_lastInviteKey, now);
    if (!context.mounted) return;
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (_) => const _InviteSheet(),
    );
  }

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
