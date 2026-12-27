import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import '../l10n/game_framework_localizations.dart';
import '../usage.dart';

final Uri _policy = Uri.parse(
  'https://ilkesever.github.io/nearby_games/privacy-policy.html',
);

/// Permanent link on the home screen to allow or refuse usage data. Also starts
/// [Usage], and asks on its own where the player has to agree first.
class UsageLink extends StatefulWidget {
  final Color? color;

  const UsageLink({super.key, this.color});

  @override
  State<UsageLink> createState() => _UsageLinkState();
}

class _UsageLinkState extends State<UsageLink> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) async {
      final mustAsk = await Usage.start();
      if (!mustAsk || !mounted) return;
      if (ModalRoute.of(context)?.isCurrent ?? false) _ask(mustAnswer: true);
    });
  }

  void _ask({bool mustAnswer = false}) => showModalBottomSheet<void>(
    context: context,
    isDismissible: !mustAnswer,
    enableDrag: !mustAnswer,
    isScrollControlled: true,
    builder: (_) => const _UsageSheet(),
  );

  @override
  Widget build(BuildContext context) {
    return TextButton.icon(
      onPressed: _ask,
      icon: const Icon(Icons.bar_chart, size: 18),
      label: Text(
        GameFrameworkLocalizations.of(context).usageLink,
        textAlign: TextAlign.center,
      ),
      style: TextButton.styleFrom(foregroundColor: widget.color),
    );
  }
}

class _UsageSheet extends StatelessWidget {
  const _UsageSheet();

  @override
  Widget build(BuildContext context) {
    final l10n = GameFrameworkLocalizations.of(context);
    // Both answers look the same: refusing must be as easy as agreeing.
    Widget answer(String label, bool allowed) => Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: OutlinedButton(
        onPressed: () {
          Navigator.pop(context);
          Usage.allow(allowed);
        },
        style: OutlinedButton.styleFrom(
          foregroundColor: Colors.brown[700],
          minimumSize: const Size.fromHeight(52),
        ),
        child: Text(label, textAlign: TextAlign.center),
      ),
    );
    return SafeArea(
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(24, 24, 24, 8),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              l10n.usageTitle,
              textAlign: TextAlign.center,
              style: Theme.of(context).textTheme.titleLarge?.copyWith(
                fontWeight: FontWeight.bold,
                color: Colors.brown[800],
              ),
            ),
            const SizedBox(height: 8),
            Text(
              l10n.usageBody,
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 16, color: Colors.grey[700]),
            ),
            const SizedBox(height: 20),
            answer(l10n.usageYes, true),
            answer(l10n.usageNo, false),
            TextButton(
              onPressed: () async {
                try {
                  await launchUrl(
                    _policy,
                    mode: LaunchMode.externalApplication,
                  );
                } catch (_) {}
              },
              style: TextButton.styleFrom(foregroundColor: Colors.brown[700]),
              child: Text(l10n.usagePolicy),
            ),
          ],
        ),
      ),
    );
  }
}
