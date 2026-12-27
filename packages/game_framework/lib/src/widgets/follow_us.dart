import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:url_launcher/url_launcher.dart';

import '../l10n/game_framework_localizations.dart';

final Uri _instagram = Uri.parse('https://www.instagram.com/nearbygames.app/');

/// Opens our Instagram page in the Instagram app or the browser. The game itself
/// never goes online. Returns false if nothing on the device could open it.
Future<bool> openInstagram() async {
  try {
    return await launchUrl(_instagram, mode: LaunchMode.externalApplication);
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
        if (await openInstagram()) await FollowInvite.markFollowed();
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

/// Invitation to our puzzles after a finished game.
///
/// Shown at most twice: after the third game, and once more 30 days later. Anyone
/// who has opened the page, here or from [FollowLink], is never asked.
class FollowInvite {
  static const _gamesKey = 'follow_games_count';
  static const _timesShownKey = 'follow_times_shown';
  static const _lastShownKey = 'follow_last_shown_ms';
  static const _followedKey = 'follow_opened';

  static const int minGames = 3;
  static const int maxTimesShown = 2;
  static const Duration pause = Duration(days: 30);

  /// Leaves the final position visible before the sheet covers part of it.
  static const Duration delay = Duration(seconds: 2);

  static Future<void> markFollowed() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(_followedKey, true);
  }

  /// Call once per finished game. [busy] means that something else, such as the
  /// rating prompt, is already on screen: the game counts but nothing is shown.
  /// [stillOver] is asked after [delay], in case a new game has already begun.
  static Future<void> onGameCompleted(
    BuildContext context, {
    bool busy = false,
    bool Function()? stillOver,
  }) async {
    final prefs = await SharedPreferences.getInstance();
    final games = (prefs.getInt(_gamesKey) ?? 0) + 1;
    await prefs.setInt(_gamesKey, games);

    final timesShown = prefs.getInt(_timesShownKey) ?? 0;
    final lastShown = prefs.getInt(_lastShownKey);
    final now = DateTime.now().millisecondsSinceEpoch;
    if (busy ||
        games < minGames ||
        timesShown >= maxTimesShown ||
        (prefs.getBool(_followedKey) ?? false) ||
        (lastShown != null && now - lastShown < pause.inMilliseconds)) {
      return;
    }

    await Future<void>.delayed(delay);
    // Not over another screen or dialog the player has opened meanwhile.
    if (!context.mounted ||
        !(ModalRoute.of(context)?.isCurrent ?? false) ||
        !(stillOver?.call() ?? true)) {
      return;
    }
    await prefs.setInt(_timesShownKey, timesShown + 1);
    await prefs.setInt(_lastShownKey, now);
    if (!context.mounted) return;
    await showModalBottomSheet<void>(
      context: context,
      showDragHandle: true,
      isScrollControlled: true,
      builder: (_) => const _InviteSheet(),
    );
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
                if (await openInstagram()) await FollowInvite.markFollowed();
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
