import 'dart:async';

import 'package:flutter/widgets.dart';

/// Localized strings for the game_framework package.
///
/// Add the delegate to your [MaterialApp]:
/// ```dart
/// localizationsDelegates: [
///   GameFrameworkLocalizations.delegate,
///   ...GlobalMaterialLocalizations.delegates,
/// ],
/// supportedLocales: GameFrameworkLocalizations.supportedLocales,
/// ```
class GameFrameworkLocalizations {
  final Locale locale;

  GameFrameworkLocalizations(this.locale);

  static GameFrameworkLocalizations of(BuildContext context) {
    return Localizations.of<GameFrameworkLocalizations>(
      context,
      GameFrameworkLocalizations,
    )!;
  }

  static const LocalizationsDelegate<GameFrameworkLocalizations> delegate =
      _Delegate();

  static const List<Locale> supportedLocales = [
    Locale('en'),
    Locale('zh'),
    Locale('hi'),
    Locale('es'),
    Locale('fr'),
    Locale('ar'),
    Locale('bn'),
    Locale('ru'),
    Locale('pt'),
    Locale('id'),
    Locale('tr'),
    Locale('de'),
  ];

  String _t(String key) {
    final lang = _strings[locale.languageCode] ?? _strings['en']!;
    return lang[key] ?? _strings['en']![key] ?? key;
  }

  // ---------------------------------------------------------------------------
  // Lobby strings
  // ---------------------------------------------------------------------------

  String lobbyNearbyGame(String gameName) =>
      _t('lobbyNearbyGame').replaceAll('{gameName}', gameName);
  String get lobbyPlayWithSomeoneNearby => _t('lobbyPlayWithSomeoneNearby');
  String get lobbyCreateGame => _t('lobbyCreateGame');
  String get lobbyCreateGameSubtitle => _t('lobbyCreateGameSubtitle');
  String get lobbyJoinGame => _t('lobbyJoinGame');
  String get lobbyJoinGameSubtitle => _t('lobbyJoinGameSubtitle');
  String get lobbyWaitingForOpponent => _t('lobbyWaitingForOpponent');
  String get lobbyGameVisible => _t('lobbyGameVisible');
  String get lobbyNearbyGames => _t('lobbyNearbyGames');
  String lobbyLookingForGames(String gameName) =>
      _t('lobbyLookingForGames').replaceAll('{gameName}', gameName);
  String get lobbyNoGamesFound => _t('lobbyNoGamesFound');
  String get lobbyMakeSureOtherPlayer => _t('lobbyMakeSureOtherPlayer');
  String get lobbyDistanceImmediate => _t('lobbyDistanceImmediate');
  String get lobbyDistanceNear => _t('lobbyDistanceNear');
  String get lobbyDistanceFar => _t('lobbyDistanceFar');
  String get lobbyDistanceUnknown => _t('lobbyDistanceUnknown');
  String get lobbyJoinButton => _t('lobbyJoinButton');

  // ---------------------------------------------------------------------------
  // Game scaffold strings
  // ---------------------------------------------------------------------------

  String get gameResign => _t('gameResign');
  String get gameOfferDraw => _t('gameOfferDraw');
  String get gameDrawOfferSent => _t('gameDrawOfferSent');
  String get gameResignTitle => _t('gameResignTitle');
  String get gameResignContent => _t('gameResignContent');
  String get gameCancel => _t('gameCancel');
  String get gameLeaveTitle => _t('gameLeaveTitle');
  String get gameLeaveContent => _t('gameLeaveContent');
  String get gameStay => _t('gameStay');
  String get gameLeave => _t('gameLeave');
  String get gameTurn => _t('gameTurn');
  String get gameWaiting => _t('gameWaiting');
  String get gameYourTurn => _t('gameYourTurn');
  String get gameOpponentTurn => _t('gameOpponentTurn');
  String get gameOver => _t('gameOver');
  String get gameConnectionLost => _t('gameConnectionLost');
  String get gameOpponent => _t('gameOpponent');
  String get gameYou => _t('gameYou');

  // ---------------------------------------------------------------------------
  // Rating and Instagram strings
  // ---------------------------------------------------------------------------

  String get rateLink => _t('rateLink');
  String get followLink => _t('followLink');
  String get followTitle => _t('followTitle');
  String get followBody => _t('followBody');
  String get followButton => _t('followButton');
  String get followLater => _t('followLater');
  String get usageLink => _t('usageLink');
  String get usageTitle => _t('usageTitle');
  String get usageBody => _t('usageBody');
  String get usageYes => _t('usageYes');
  String get usageNo => _t('usageNo');
  String get usagePolicy => _t('usagePolicy');
}

// =============================================================================
// Delegate
// =============================================================================

class _Delegate extends LocalizationsDelegate<GameFrameworkLocalizations> {
  const _Delegate();

  static const _supportedLanguages = {
    'en', 'zh', 'hi', 'es', 'fr', 'ar', 'bn', 'ru', 'pt', 'id', 'tr', 'de',
  };

  @override
  bool isSupported(Locale locale) =>
      _supportedLanguages.contains(locale.languageCode);

  @override
  Future<GameFrameworkLocalizations> load(Locale locale) async =>
      GameFrameworkLocalizations(locale);

  @override
  bool shouldReload(_Delegate old) => false;
}

// =============================================================================
// Translations map
// =============================================================================

const Map<String, Map<String, String>> _strings = {
  // -------------------------------------------------------------------------
  'en': {
    'lobbyNearbyGame': 'Nearby {gameName}',
    'lobbyPlayWithSomeoneNearby': 'Play with someone nearby using Bluetooth',
    'lobbyCreateGame': 'Create Game',
    'lobbyCreateGameSubtitle': 'Host a game and wait for a player',
    'lobbyJoinGame': 'Join Game',
    'lobbyJoinGameSubtitle': 'Find a nearby game to join',
    'lobbyWaitingForOpponent': 'Waiting for opponent...',
    'lobbyGameVisible': 'Your game is visible to nearby players',
    'lobbyNearbyGames': 'Nearby Games',
    'lobbyLookingForGames': 'Looking for {gameName} games nearby...',
    'lobbyNoGamesFound': 'No games found yet',
    'lobbyMakeSureOtherPlayer':
        'Make sure the other player has created a game',
    'lobbyDistanceImmediate': 'Very close',
    'lobbyDistanceNear': 'Nearby',
    'lobbyDistanceFar': 'Far away',
    'lobbyDistanceUnknown': 'Distance unknown',
    'lobbyJoinButton': 'Join',
    'gameResign': 'Resign',
    'gameOfferDraw': 'Offer Draw',
    'gameDrawOfferSent': 'Draw offer sent',
    'gameResignTitle': 'Resign?',
    'gameResignContent': 'Are you sure you want to resign this game?',
    'gameCancel': 'Cancel',
    'gameLeaveTitle': 'Leave Game?',
    'gameLeaveContent':
        'Leaving will end the current game. Are you sure?',
    'gameStay': 'Stay',
    'gameLeave': 'Leave',
    'gameTurn': 'Turn',
    'gameWaiting': 'Waiting for game to start...',
    'gameYourTurn': 'Your turn',
    'gameOpponentTurn': "Opponent's turn",
    'gameOver': 'Game Over',
    'gameConnectionLost': 'Connection lost',
    'gameOpponent': 'Opponent',
    'gameYou': 'You',
    'rateLink': 'Rate the app',
    'followLink': 'Instagram',
    'followTitle': 'Like the game? Follow us!',
    'followBody': 'It\'s completely free, with no ads. Following us on Instagram is a great way to support it, and you get new puzzles too.',
    'followButton': 'Follow on Instagram',
    'followLater': 'Not now',
    'usageLink': 'Usage data',
    'usageTitle': 'Help us improve the game?',
    'usageBody': 'May we collect usage data, such as whether a game was finished or a connection failed? It goes to Google Analytics with a random ID, never your name. The game works the same either way, and you can change your mind on the home screen.',
    'usageYes': 'Allow',
    'usageNo': 'Don\'t allow',
    'usagePolicy': 'Privacy policy',
  },
  // -------------------------------------------------------------------------
  'zh': {
    'lobbyNearbyGame': '附近的{gameName}',
    'lobbyPlayWithSomeoneNearby': '通过蓝牙与附近的人对弈',
    'lobbyCreateGame': '创建游戏',
    'lobbyCreateGameSubtitle': '创建游戏并等待玩家',
    'lobbyJoinGame': '加入游戏',
    'lobbyJoinGameSubtitle': '寻找附近的游戏加入',
    'lobbyWaitingForOpponent': '等待对手...',
    'lobbyGameVisible': '您的游戏对附近玩家可见',
    'lobbyNearbyGames': '附近游戏',
    'lobbyLookingForGames': '正在寻找附近的{gameName}游戏...',
    'lobbyNoGamesFound': '暂无游戏',
    'lobbyMakeSureOtherPlayer': '请确保对方已创建游戏',
    'lobbyDistanceImmediate': '非常近',
    'lobbyDistanceNear': '附近',
    'lobbyDistanceFar': '较远',
    'lobbyDistanceUnknown': '距离未知',
    'lobbyJoinButton': '加入',
    'gameResign': '认输',
    'gameOfferDraw': '提和',
    'gameDrawOfferSent': '已发送提和请求',
    'gameResignTitle': '认输？',
    'gameResignContent': '确定要认输吗？',
    'gameCancel': '取消',
    'gameLeaveTitle': '离开游戏？',
    'gameLeaveContent': '离开将结束当前游戏。确定吗？',
    'gameStay': '留下',
    'gameLeave': '离开',
    'gameTurn': '回合',
    'gameWaiting': '等待游戏开始...',
    'gameYourTurn': '您的回合',
    'gameOpponentTurn': '对手的回合',
    'gameOver': '游戏结束',
    'gameConnectionLost': '连接断开',
    'gameOpponent': '对手',
    'gameYou': '你',
    'rateLink': '给应用评分',
    'followLink': 'Instagram',
    'followTitle': '喜欢这款游戏吗？关注我们吧！',
    'followBody': '游戏完全免费，没有广告。在 Instagram 上关注我们就是最好的支持，还能看到新谜题。',
    'followButton': '在 Instagram 上关注',
    'followLater': '以后再说',
    'usageLink': '使用数据',
    'usageTitle': '愿意帮助我们改进游戏吗？',
    'usageBody': '我们可以收集使用数据吗？例如对局是否完成、连接是否失败。数据会连同一个随机 ID 发送到 Google Analytics，绝不包含你的名字。无论如何选择，游戏功能都一样，你也可以随时在主屏幕上更改。',
    'usageYes': '允许',
    'usageNo': '不允许',
    'usagePolicy': '隐私政策',
  },
  // -------------------------------------------------------------------------
  'hi': {
    'lobbyNearbyGame': 'नज़दीक {gameName}',
    'lobbyPlayWithSomeoneNearby': 'ब्लूटूथ के ज़रिए किसी नज़दीकी के साथ खेलें',
    'lobbyCreateGame': 'गेम बनाएं',
    'lobbyCreateGameSubtitle': 'गेम होस्ट करें और खिलाड़ी का इंतजार करें',
    'lobbyJoinGame': 'गेम जॉइन करें',
    'lobbyJoinGameSubtitle': 'नज़दीक का गेम ढूंढें',
    'lobbyWaitingForOpponent': 'प्रतिद्वंद्वी का इंतजार...',
    'lobbyGameVisible': 'आपका गेम नज़दीकी खिलाड़ियों को दिख रहा है',
    'lobbyNearbyGames': 'नज़दीकी गेम',
    'lobbyLookingForGames': 'नज़दीक {gameName} गेम ढूंढा जा रहा है...',
    'lobbyNoGamesFound': 'अभी कोई गेम नहीं मिला',
    'lobbyMakeSureOtherPlayer': 'सुनिश्चित करें कि दूसरे खिलाड़ी ने गेम बनाया हो',
    'lobbyDistanceImmediate': 'बहुत पास',
    'lobbyDistanceNear': 'नज़दीक',
    'lobbyDistanceFar': 'दूर',
    'lobbyDistanceUnknown': 'दूरी अज्ञात',
    'lobbyJoinButton': 'जॉइन करें',
    'gameResign': 'हार मानें',
    'gameOfferDraw': 'ड्रॉ ऑफर करें',
    'gameDrawOfferSent': 'ड्रॉ ऑफर भेजा गया',
    'gameResignTitle': 'हार मानें?',
    'gameResignContent': 'क्या आप वाकई यह गेम छोड़ना चाहते हैं?',
    'gameCancel': 'रद्द करें',
    'gameLeaveTitle': 'गेम छोड़ें?',
    'gameLeaveContent': 'छोड़ने से यह गेम समाप्त हो जाएगा। क्या आप सुनिश्चित हैं?',
    'gameStay': 'रहें',
    'gameLeave': 'छोड़ें',
    'gameTurn': 'मोड़',
    'gameWaiting': 'गेम शुरू होने का इंतजार...',
    'gameYourTurn': 'आपकी बारी',
    'gameOpponentTurn': 'प्रतिद्वंद्वी की बारी',
    'gameOver': 'गेम खत्म',
    'gameConnectionLost': 'कनेक्शन टूट गया',
    'gameOpponent': 'प्रतिद्वंद्वी',
    'gameYou': 'आप',
    'rateLink': 'ऐप को रेटिंग दें',
    'followLink': 'Instagram',
    'followTitle': 'गेम पसंद आया? हमें फ़ॉलो करें!',
    'followBody': 'यह पूरी तरह मुफ़्त है और इसमें कोई विज्ञापन नहीं है। Instagram पर फ़ॉलो करके हमारा साथ दें और नई पहेलियाँ भी पाएँ।',
    'followButton': 'Instagram पर फ़ॉलो करें',
    'followLater': 'अभी नहीं',
    'usageLink': 'उपयोग डेटा',
    'usageTitle': 'गेम को बेहतर बनाने में मदद करेंगे?',
    'usageBody': 'क्या हम उपयोग डेटा इकट्ठा कर सकते हैं, जैसे गेम पूरा हुआ या कनेक्शन नहीं बना? यह एक रैंडम आईडी के साथ Google Analytics को जाता है, आपका नाम कभी नहीं। गेम दोनों स्थितियों में एक जैसा चलता है, और आप होम स्क्रीन पर अपना फ़ैसला बदल सकते हैं।',
    'usageYes': 'अनुमति दें',
    'usageNo': 'अनुमति न दें',
    'usagePolicy': 'गोपनीयता नीति',
  },
  // -------------------------------------------------------------------------
  'es': {
    'lobbyNearbyGame': '{gameName} cercano',
    'lobbyPlayWithSomeoneNearby': 'Juega con alguien cercano usando Bluetooth',
    'lobbyCreateGame': 'Crear partida',
    'lobbyCreateGameSubtitle': 'Hospeda una partida y espera a un jugador',
    'lobbyJoinGame': 'Unirse a partida',
    'lobbyJoinGameSubtitle': 'Encuentra una partida cercana para unirte',
    'lobbyWaitingForOpponent': 'Esperando al oponente...',
    'lobbyGameVisible': 'Tu partida es visible para los jugadores cercanos',
    'lobbyNearbyGames': 'Partidas cercanas',
    'lobbyLookingForGames': 'Buscando partidas de {gameName} cercanas...',
    'lobbyNoGamesFound': 'No se encontraron partidas',
    'lobbyMakeSureOtherPlayer':
        'Asegúrate de que el otro jugador haya creado una partida',
    'lobbyDistanceImmediate': 'Muy cerca',
    'lobbyDistanceNear': 'Cerca',
    'lobbyDistanceFar': 'Lejos',
    'lobbyDistanceUnknown': 'Distancia desconocida',
    'lobbyJoinButton': 'Unirse',
    'gameResign': 'Rendirse',
    'gameOfferDraw': 'Ofrecer tablas',
    'gameDrawOfferSent': 'Oferta de tablas enviada',
    'gameResignTitle': '¿Rendirse?',
    'gameResignContent': '¿Estás seguro de que quieres rendirte?',
    'gameCancel': 'Cancelar',
    'gameLeaveTitle': '¿Salir de la partida?',
    'gameLeaveContent': 'Salir terminará la partida actual. ¿Estás seguro?',
    'gameStay': 'Quedarse',
    'gameLeave': 'Salir',
    'gameTurn': 'Turno',
    'gameWaiting': 'Esperando que empiece la partida...',
    'gameYourTurn': 'Tu turno',
    'gameOpponentTurn': 'Turno del oponente',
    'gameOver': 'Fin de la partida',
    'gameConnectionLost': 'Conexión perdida',
    'gameOpponent': 'Oponente',
    'gameYou': 'Tú',
    'rateLink': 'Valorar la app',
    'followLink': 'Instagram',
    'followTitle': '¿Te gusta el juego? ¡Síguenos!',
    'followBody': 'Es totalmente gratis y sin anuncios. Seguirnos en Instagram es una gran forma de apoyarlo, y además verás nuevos retos.',
    'followButton': 'Seguir en Instagram',
    'followLater': 'Ahora no',
    'usageLink': 'Datos de uso',
    'usageTitle': '¿Nos ayudas a mejorar el juego?',
    'usageBody': '¿Podemos recopilar datos de uso, por ejemplo si una partida se terminó o si falló la conexión? Se envían a Google Analytics con un identificador aleatorio, nunca con tu nombre. El juego funciona igual en ambos casos y puedes cambiar de opinión en la pantalla de inicio.',
    'usageYes': 'Permitir',
    'usageNo': 'No permitir',
    'usagePolicy': 'Política de privacidad',
  },
  // -------------------------------------------------------------------------
  'fr': {
    'lobbyNearbyGame': '{gameName} à proximité',
    'lobbyPlayWithSomeoneNearby':
        'Jouez avec quelqu\'un à proximité via Bluetooth',
    'lobbyCreateGame': 'Créer une partie',
    'lobbyCreateGameSubtitle': 'Héberger une partie et attendre un joueur',
    'lobbyJoinGame': 'Rejoindre une partie',
    'lobbyJoinGameSubtitle': 'Trouver une partie à proximité',
    'lobbyWaitingForOpponent': 'En attente d\'un adversaire...',
    'lobbyGameVisible': 'Votre partie est visible des joueurs à proximité',
    'lobbyNearbyGames': 'Parties à proximité',
    'lobbyLookingForGames':
        'Recherche de parties {gameName} à proximité...',
    'lobbyNoGamesFound': 'Aucune partie trouvée',
    'lobbyMakeSureOtherPlayer':
        'Assurez-vous que l\'autre joueur a créé une partie',
    'lobbyDistanceImmediate': 'Très proche',
    'lobbyDistanceNear': 'À proximité',
    'lobbyDistanceFar': 'Loin',
    'lobbyDistanceUnknown': 'Distance inconnue',
    'lobbyJoinButton': 'Rejoindre',
    'gameResign': 'Abandonner',
    'gameOfferDraw': 'Proposer nulle',
    'gameDrawOfferSent': 'Proposition de nulle envoyée',
    'gameResignTitle': 'Abandonner ?',
    'gameResignContent': 'Êtes-vous sûr de vouloir abandonner ?',
    'gameCancel': 'Annuler',
    'gameLeaveTitle': 'Quitter la partie ?',
    'gameLeaveContent':
        'Quitter mettra fin à la partie en cours. Êtes-vous sûr ?',
    'gameStay': 'Rester',
    'gameLeave': 'Quitter',
    'gameTurn': 'Tour',
    'gameWaiting': 'En attente du début de la partie...',
    'gameYourTurn': 'Votre tour',
    'gameOpponentTurn': 'Tour de l\'adversaire',
    'gameOver': 'Partie terminée',
    'gameConnectionLost': 'Connexion perdue',
    'gameOpponent': 'Adversaire',
    'gameYou': 'Vous',
    'rateLink': 'Noter l\'appli',
    'followLink': 'Instagram',
    'followTitle': 'Le jeu vous plaît ? Suivez-nous !',
    'followBody': 'Il est entièrement gratuit et sans publicité. Nous suivre sur Instagram est une belle façon de le soutenir, avec de nouvelles énigmes en prime.',
    'followButton': 'Suivre sur Instagram',
    'followLater': 'Plus tard',
    'usageLink': 'Données d\'utilisation',
    'usageTitle': 'Nous aider à améliorer le jeu ?',
    'usageBody': 'Pouvons-nous recueillir des données d\'utilisation, par exemple si une partie a été terminée ou si une connexion a échoué ? Elles sont envoyées à Google Analytics avec un identifiant aléatoire, jamais votre nom. Le jeu fonctionne de la même façon dans les deux cas, et vous pouvez changer d\'avis sur l\'écran d\'accueil.',
    'usageYes': 'Autoriser',
    'usageNo': 'Ne pas autoriser',
    'usagePolicy': 'Politique de confidentialité',
  },
  // -------------------------------------------------------------------------
  'ar': {
    'lobbyNearbyGame': '{gameName} القريب',
    'lobbyPlayWithSomeoneNearby': 'العب مع شخص قريب عبر البلوتوث',
    'lobbyCreateGame': 'إنشاء لعبة',
    'lobbyCreateGameSubtitle': 'استضف لعبة وانتظر لاعباً',
    'lobbyJoinGame': 'الانضمام إلى لعبة',
    'lobbyJoinGameSubtitle': 'ابحث عن لعبة قريبة للانضمام',
    'lobbyWaitingForOpponent': 'في انتظار المنافس...',
    'lobbyGameVisible': 'لعبتك مرئية للاعبين القريبين',
    'lobbyNearbyGames': 'الألعاب القريبة',
    'lobbyLookingForGames': 'البحث عن ألعاب {gameName} القريبة...',
    'lobbyNoGamesFound': 'لم يتم العثور على ألعاب',
    'lobbyMakeSureOtherPlayer': 'تأكد من أن اللاعب الآخر قد أنشأ لعبة',
    'lobbyDistanceImmediate': 'قريب جداً',
    'lobbyDistanceNear': 'قريب',
    'lobbyDistanceFar': 'بعيد',
    'lobbyDistanceUnknown': 'المسافة غير معروفة',
    'lobbyJoinButton': 'انضمام',
    'gameResign': 'استسلام',
    'gameOfferDraw': 'عرض تعادل',
    'gameDrawOfferSent': 'تم إرسال عرض التعادل',
    'gameResignTitle': 'استسلام؟',
    'gameResignContent': 'هل أنت متأكد من رغبتك في الاستسلام؟',
    'gameCancel': 'إلغاء',
    'gameLeaveTitle': 'مغادرة اللعبة؟',
    'gameLeaveContent': 'المغادرة ستنهي اللعبة الحالية. هل أنت متأكد؟',
    'gameStay': 'البقاء',
    'gameLeave': 'مغادرة',
    'gameTurn': 'دور',
    'gameWaiting': 'في انتظار بدء اللعبة...',
    'gameYourTurn': 'دورك',
    'gameOpponentTurn': 'دور المنافس',
    'gameOver': 'انتهت اللعبة',
    'gameConnectionLost': 'انقطع الاتصال',
    'gameOpponent': 'المنافس',
    'gameYou': 'أنت',
    'rateLink': 'قيّم التطبيق',
    'followLink': 'إنستغرام',
    'followTitle': 'هل أعجبتك اللعبة؟ تابعنا!',
    'followBody': 'اللعبة مجانية بالكامل وبلا إعلانات. متابعتنا على إنستغرام طريقة رائعة لدعمها، وستصلك ألغاز جديدة أيضًا.',
    'followButton': 'تابعنا على إنستغرام',
    'followLater': 'ليس الآن',
    'usageLink': 'بيانات الاستخدام',
    'usageTitle': 'هل تساعدنا في تحسين اللعبة؟',
    'usageBody': 'هل يمكننا جمع بيانات الاستخدام، مثل اكتمال اللعبة أو فشل الاتصال؟ تُرسل إلى Google Analytics مع معرّف عشوائي، ولا تتضمن اسمك أبدًا. تعمل اللعبة بالطريقة نفسها في الحالتين، ويمكنك تغيير رأيك من الشاشة الرئيسية.',
    'usageYes': 'السماح',
    'usageNo': 'عدم السماح',
    'usagePolicy': 'سياسة الخصوصية',
  },
  // -------------------------------------------------------------------------
  'bn': {
    'lobbyNearbyGame': 'কাছের {gameName}',
    'lobbyPlayWithSomeoneNearby': 'ব্লুটুথের মাধ্যমে কাছের কারো সাথে খেলুন',
    'lobbyCreateGame': 'গেম তৈরি করুন',
    'lobbyCreateGameSubtitle': 'গেম হোস্ট করুন এবং খেলোয়াড়ের জন্য অপেক্ষা করুন',
    'lobbyJoinGame': 'গেমে যোগ দিন',
    'lobbyJoinGameSubtitle': 'কাছের গেম খুঁজুন',
    'lobbyWaitingForOpponent': 'প্রতিপক্ষের জন্য অপেক্ষা করছি...',
    'lobbyGameVisible': 'আপনার গেম কাছের খেলোয়াড়দের কাছে দৃশ্যমান',
    'lobbyNearbyGames': 'কাছের গেম',
    'lobbyLookingForGames': 'কাছের {gameName} গেম খোঁজা হচ্ছে...',
    'lobbyNoGamesFound': 'এখনো কোনো গেম পাওয়া যায়নি',
    'lobbyMakeSureOtherPlayer': 'নিশ্চিত করুন যে অন্য খেলোয়াড় একটি গেম তৈরি করেছেন',
    'lobbyDistanceImmediate': 'খুব কাছে',
    'lobbyDistanceNear': 'কাছে',
    'lobbyDistanceFar': 'দূরে',
    'lobbyDistanceUnknown': 'দূরত্ব অজানা',
    'lobbyJoinButton': 'যোগ দিন',
    'gameResign': 'হার মানুন',
    'gameOfferDraw': 'ড্র অফার করুন',
    'gameDrawOfferSent': 'ড্র অফার পাঠানো হয়েছে',
    'gameResignTitle': 'হার মানবেন?',
    'gameResignContent': 'আপনি কি সত্যিই এই গেম ছেড়ে দিতে চান?',
    'gameCancel': 'বাতিল',
    'gameLeaveTitle': 'গেম ছাড়বেন?',
    'gameLeaveContent': 'ছেড়ে গেলে বর্তমান গেম শেষ হবে। নিশ্চিত?',
    'gameStay': 'থাকুন',
    'gameLeave': 'ছাড়ুন',
    'gameTurn': 'পালা',
    'gameWaiting': 'গেম শুরুর জন্য অপেক্ষা করছি...',
    'gameYourTurn': 'আপনার পালা',
    'gameOpponentTurn': 'প্রতিপক্ষের পালা',
    'gameOver': 'গেম শেষ',
    'gameConnectionLost': 'সংযোগ বিচ্ছিন্ন',
    'gameOpponent': 'প্রতিপক্ষ',
    'gameYou': 'আপনি',
    'rateLink': 'অ্যাপটি রেট করুন',
    'followLink': 'Instagram',
    'followTitle': 'গেমটি ভালো লাগছে? আমাদের ফলো করুন!',
    'followBody': 'এটি সম্পূর্ণ বিনামূল্যে, কোনো বিজ্ঞাপন নেই। Instagram-এ ফলো করে আমাদের পাশে থাকুন, নতুন ধাঁধাও পাবেন।',
    'followButton': 'Instagram-এ ফলো করুন',
    'followLater': 'এখন না',
    'usageLink': 'ব্যবহারের তথ্য',
    'usageTitle': 'গেমটি আরও ভালো করতে সাহায্য করবেন?',
    'usageBody': 'আমরা কি ব্যবহারের তথ্য সংগ্রহ করতে পারি, যেমন খেলা শেষ হয়েছে কি না বা সংযোগ ব্যর্থ হয়েছে কি না? এটি একটি এলোমেলো আইডি সহ Google Analytics-এ যায়, আপনার নাম কখনোই নয়। দুই ক্ষেত্রেই গেম একইভাবে চলে, আর হোম স্ক্রিনে আপনি সিদ্ধান্ত বদলাতে পারবেন।',
    'usageYes': 'অনুমতি দিন',
    'usageNo': 'অনুমতি দেবেন না',
    'usagePolicy': 'গোপনীয়তা নীতি',
  },
  // -------------------------------------------------------------------------
  'ru': {
    'lobbyNearbyGame': '{gameName} рядом',
    'lobbyPlayWithSomeoneNearby': 'Играйте с кем-то поблизости через Bluetooth',
    'lobbyCreateGame': 'Создать игру',
    'lobbyCreateGameSubtitle': 'Создайте игру и ждите игрока',
    'lobbyJoinGame': 'Присоединиться к игре',
    'lobbyJoinGameSubtitle': 'Найти игру поблизости',
    'lobbyWaitingForOpponent': 'Ожидание соперника...',
    'lobbyGameVisible': 'Ваша игра видна игрокам поблизости',
    'lobbyNearbyGames': 'Игры поблизости',
    'lobbyLookingForGames': 'Поиск игр {gameName} поблизости...',
    'lobbyNoGamesFound': 'Игры не найдены',
    'lobbyMakeSureOtherPlayer': 'Убедитесь, что другой игрок создал игру',
    'lobbyDistanceImmediate': 'Очень близко',
    'lobbyDistanceNear': 'Рядом',
    'lobbyDistanceFar': 'Далеко',
    'lobbyDistanceUnknown': 'Расстояние неизвестно',
    'lobbyJoinButton': 'Присоединиться',
    'gameResign': 'Сдаться',
    'gameOfferDraw': 'Предложить ничью',
    'gameDrawOfferSent': 'Предложение ничьей отправлено',
    'gameResignTitle': 'Сдаться?',
    'gameResignContent': 'Вы уверены, что хотите сдаться?',
    'gameCancel': 'Отмена',
    'gameLeaveTitle': 'Выйти из игры?',
    'gameLeaveContent': 'Выход завершит текущую игру. Вы уверены?',
    'gameStay': 'Остаться',
    'gameLeave': 'Выйти',
    'gameTurn': 'Ход',
    'gameWaiting': 'Ожидание начала игры...',
    'gameYourTurn': 'Ваш ход',
    'gameOpponentTurn': 'Ход соперника',
    'gameOver': 'Игра окончена',
    'gameConnectionLost': 'Соединение потеряно',
    'gameOpponent': 'Соперник',
    'gameYou': 'Вы',
    'rateLink': 'Оценить',
    'followLink': 'Instagram',
    'followTitle': 'Нравится игра? Подпишитесь!',
    'followBody': 'Она полностью бесплатная и без рекламы. Подписка на нас в Instagram — отличная поддержка, а ещё там новые задачи.',
    'followButton': 'Подписаться в Instagram',
    'followLater': 'Не сейчас',
    'usageLink': 'Данные об использовании',
    'usageTitle': 'Поможете улучшить игру?',
    'usageBody': 'Можно ли нам собирать данные об использовании, например была ли партия доиграна и удалось ли подключиться? Они отправляются в Google Analytics со случайным идентификатором, без вашего имени. Игра работает одинаково в любом случае, а изменить решение можно на главном экране.',
    'usageYes': 'Разрешить',
    'usageNo': 'Не разрешать',
    'usagePolicy': 'Политика конфиденциальности',
  },
  // -------------------------------------------------------------------------
  'pt': {
    'lobbyNearbyGame': '{gameName} próximo',
    'lobbyPlayWithSomeoneNearby': 'Jogue com alguém próximo via Bluetooth',
    'lobbyCreateGame': 'Criar partida',
    'lobbyCreateGameSubtitle': 'Hospede uma partida e aguarde um jogador',
    'lobbyJoinGame': 'Entrar na partida',
    'lobbyJoinGameSubtitle': 'Encontre uma partida próxima para entrar',
    'lobbyWaitingForOpponent': 'Aguardando oponente...',
    'lobbyGameVisible': 'Sua partida está visível para jogadores próximos',
    'lobbyNearbyGames': 'Partidas próximas',
    'lobbyLookingForGames': 'Procurando partidas de {gameName} próximas...',
    'lobbyNoGamesFound': 'Nenhuma partida encontrada',
    'lobbyMakeSureOtherPlayer':
        'Certifique-se de que o outro jogador criou uma partida',
    'lobbyDistanceImmediate': 'Muito perto',
    'lobbyDistanceNear': 'Próximo',
    'lobbyDistanceFar': 'Longe',
    'lobbyDistanceUnknown': 'Distância desconhecida',
    'lobbyJoinButton': 'Entrar',
    'gameResign': 'Render',
    'gameOfferDraw': 'Oferecer empate',
    'gameDrawOfferSent': 'Oferta de empate enviada',
    'gameResignTitle': 'Render?',
    'gameResignContent': 'Tem certeza que deseja se render?',
    'gameCancel': 'Cancelar',
    'gameLeaveTitle': 'Sair da partida?',
    'gameLeaveContent': 'Sair encerrará a partida atual. Tem certeza?',
    'gameStay': 'Ficar',
    'gameLeave': 'Sair',
    'gameTurn': 'Vez',
    'gameWaiting': 'Aguardando início da partida...',
    'gameYourTurn': 'Sua vez',
    'gameOpponentTurn': 'Vez do oponente',
    'gameOver': 'Fim de jogo',
    'gameConnectionLost': 'Conexão perdida',
    'gameOpponent': 'Oponente',
    'gameYou': 'Você',
    'rateLink': 'Avaliar o app',
    'followLink': 'Instagram',
    'followTitle': 'Gostou do jogo? Siga a gente!',
    'followBody': 'Ele é totalmente grátis e sem anúncios. Seguir a gente no Instagram é uma ótima forma de apoiar, e você ainda recebe novos desafios.',
    'followButton': 'Seguir no Instagram',
    'followLater': 'Agora não',
    'usageLink': 'Dados de uso',
    'usageTitle': 'Quer nos ajudar a melhorar o jogo?',
    'usageBody': 'Podemos coletar dados de uso, por exemplo se uma partida terminou ou se a conexão falhou? Eles vão para o Google Analytics com um identificador aleatório, nunca com o seu nome. O jogo funciona igual nos dois casos, e você pode mudar de ideia na tela inicial.',
    'usageYes': 'Permitir',
    'usageNo': 'Não permitir',
    'usagePolicy': 'Política de privacidade',
  },
  // -------------------------------------------------------------------------
  'id': {
    'lobbyNearbyGame': '{gameName} Terdekat',
    'lobbyPlayWithSomeoneNearby':
        'Bermain dengan seseorang di dekatmu menggunakan Bluetooth',
    'lobbyCreateGame': 'Buat Permainan',
    'lobbyCreateGameSubtitle': 'Jadikan tuan rumah dan tunggu pemain',
    'lobbyJoinGame': 'Bergabung ke Permainan',
    'lobbyJoinGameSubtitle': 'Cari permainan terdekat untuk bergabung',
    'lobbyWaitingForOpponent': 'Menunggu lawan...',
    'lobbyGameVisible': 'Permainanmu terlihat oleh pemain terdekat',
    'lobbyNearbyGames': 'Permainan Terdekat',
    'lobbyLookingForGames': 'Mencari permainan {gameName} terdekat...',
    'lobbyNoGamesFound': 'Belum ada permainan ditemukan',
    'lobbyMakeSureOtherPlayer':
        'Pastikan pemain lain sudah membuat permainan',
    'lobbyDistanceImmediate': 'Sangat dekat',
    'lobbyDistanceNear': 'Di dekat',
    'lobbyDistanceFar': 'Jauh',
    'lobbyDistanceUnknown': 'Jarak tidak diketahui',
    'lobbyJoinButton': 'Bergabung',
    'gameResign': 'Menyerah',
    'gameOfferDraw': 'Tawarkan Remis',
    'gameDrawOfferSent': 'Tawaran remis terkirim',
    'gameResignTitle': 'Menyerah?',
    'gameResignContent': 'Yakin ingin menyerah dari permainan ini?',
    'gameCancel': 'Batal',
    'gameLeaveTitle': 'Keluar dari Permainan?',
    'gameLeaveContent': 'Keluar akan mengakhiri permainan saat ini. Yakin?',
    'gameStay': 'Tetap',
    'gameLeave': 'Keluar',
    'gameTurn': 'Giliran',
    'gameWaiting': 'Menunggu permainan dimulai...',
    'gameYourTurn': 'Giliranmu',
    'gameOpponentTurn': 'Giliran lawan',
    'gameOver': 'Permainan Selesai',
    'gameConnectionLost': 'Koneksi terputus',
    'gameOpponent': 'Lawan',
    'gameYou': 'Kamu',
    'rateLink': 'Beri nilai',
    'followLink': 'Instagram',
    'followTitle': 'Suka game ini? Ikuti kami!',
    'followBody': 'Game ini sepenuhnya gratis dan tanpa iklan. Mengikuti kami di Instagram adalah dukungan besar, dan kamu juga dapat teka-teki baru.',
    'followButton': 'Ikuti di Instagram',
    'followLater': 'Nanti saja',
    'usageLink': 'Data penggunaan',
    'usageTitle': 'Bantu kami menyempurnakan game?',
    'usageBody': 'Bolehkah kami mengumpulkan data penggunaan, misalnya apakah permainan selesai atau koneksi gagal? Data dikirim ke Google Analytics dengan ID acak, tidak pernah dengan namamu. Game berjalan sama saja apa pun pilihanmu, dan kamu bisa mengubahnya di layar utama.',
    'usageYes': 'Izinkan',
    'usageNo': 'Jangan izinkan',
    'usagePolicy': 'Kebijakan privasi',
  },
  // -------------------------------------------------------------------------
  'de': {
    'lobbyNearbyGame': '{gameName} in der Nähe',
    'lobbyPlayWithSomeoneNearby': 'Spiele per Bluetooth mit jemandem in der Nähe',
    'lobbyCreateGame': 'Spiel erstellen',
    'lobbyCreateGameSubtitle': 'Spiel hosten und auf einen Spieler warten',
    'lobbyJoinGame': 'Spiel beitreten',
    'lobbyJoinGameSubtitle': 'Ein Spiel in der Nähe finden und beitreten',
    'lobbyWaitingForOpponent': 'Warte auf Gegner...',
    'lobbyGameVisible': 'Dein Spiel ist für Spieler in der Nähe sichtbar',
    'lobbyNearbyGames': 'Spiele in der Nähe',
    'lobbyLookingForGames': 'Suche nach {gameName}-Spielen in der Nähe...',
    'lobbyNoGamesFound': 'Noch keine Spiele gefunden',
    'lobbyMakeSureOtherPlayer': 'Stelle sicher, dass der andere Spieler ein Spiel erstellt hat',
    'lobbyDistanceImmediate': 'Sehr nah',
    'lobbyDistanceNear': 'In der Nähe',
    'lobbyDistanceFar': 'Weit entfernt',
    'lobbyDistanceUnknown': 'Entfernung unbekannt',
    'lobbyJoinButton': 'Beitreten',
    'gameResign': 'Aufgeben',
    'gameOfferDraw': 'Remis anbieten',
    'gameDrawOfferSent': 'Remisangebot gesendet',
    'gameResignTitle': 'Aufgeben?',
    'gameResignContent': 'Möchtest du dieses Spiel wirklich aufgeben?',
    'gameCancel': 'Abbrechen',
    'gameLeaveTitle': 'Spiel verlassen?',
    'gameLeaveContent': 'Das aktuelle Spiel wird beendet. Bist du sicher?',
    'gameStay': 'Bleiben',
    'gameLeave': 'Verlassen',
    'gameTurn': 'Zug',
    'gameWaiting': 'Warte auf Spielstart...',
    'gameYourTurn': 'Du bist dran',
    'gameOpponentTurn': 'Gegner ist dran',
    'gameOver': 'Spiel beendet',
    'gameConnectionLost': 'Verbindung unterbrochen',
    'gameOpponent': 'Gegner',
    'gameYou': 'Du',
    'rateLink': 'App bewerten',
    'followLink': 'Instagram',
    'followTitle': 'Gefällt dir das Spiel? Folge uns!',
    'followBody': 'Es ist komplett kostenlos und ohne Werbung. Wenn du uns auf Instagram folgst, unterstützt du uns und bekommst neue Rätsel.',
    'followButton': 'Auf Instagram folgen',
    'followLater': 'Nicht jetzt',
    'usageLink': 'Nutzungsdaten',
    'usageTitle': 'Hilfst du uns, das Spiel zu verbessern?',
    'usageBody': 'Dürfen wir Nutzungsdaten erfassen, zum Beispiel ob eine Partie beendet wurde oder eine Verbindung fehlschlug? Sie gehen mit einer zufälligen ID an Google Analytics, nie mit deinem Namen. Das Spiel funktioniert in beiden Fällen gleich, und du kannst deine Wahl auf dem Startbildschirm ändern.',
    'usageYes': 'Erlauben',
    'usageNo': 'Nicht erlauben',
    'usagePolicy': 'Datenschutzerklärung',
  },
  // -------------------------------------------------------------------------
  'tr': {
    'lobbyNearbyGame': 'Yakınımdaki {gameName}',
    'lobbyPlayWithSomeoneNearby': 'Bluetooth ile yakınınızdaki biriyle oynayın',
    'lobbyCreateGame': 'Oyun Oluştur',
    'lobbyCreateGameSubtitle': 'Bir oyun başlatın ve oyuncu bekleyin',
    'lobbyJoinGame': 'Oyuna Katıl',
    'lobbyJoinGameSubtitle': 'Katılmak için yakın bir oyun bul',
    'lobbyWaitingForOpponent': 'Rakip bekleniyor...',
    'lobbyGameVisible': 'Oyununuz yakındaki oyunculara görünüyor',
    'lobbyNearbyGames': 'Yakındaki Oyunlar',
    'lobbyLookingForGames': 'Yakındaki {gameName} oyunları aranıyor...',
    'lobbyNoGamesFound': 'Henüz oyun bulunamadı',
    'lobbyMakeSureOtherPlayer':
        'Diğer oyuncunun bir oyun oluşturduğundan emin olun',
    'lobbyDistanceImmediate': 'Çok yakın',
    'lobbyDistanceNear': 'Yakında',
    'lobbyDistanceFar': 'Uzakta',
    'lobbyDistanceUnknown': 'Mesafe bilinmiyor',
    'lobbyJoinButton': 'Katıl',
    'gameResign': 'Teslim ol',
    'gameOfferDraw': 'Beraberlik Teklif Et',
    'gameDrawOfferSent': 'Beraberlik teklifi gönderildi',
    'gameResignTitle': 'Teslim mi olunacak?',
    'gameResignContent': 'Bu oyundan teslim olmak istediğinizden emin misiniz?',
    'gameCancel': 'İptal',
    'gameLeaveTitle': 'Oyundan Çık?',
    'gameLeaveContent': 'Çıkmak mevcut oyunu sonlandıracak. Emin misiniz?',
    'gameStay': 'Kal',
    'gameLeave': 'Çık',
    'gameTurn': 'Hamle',
    'gameWaiting': 'Oyunun başlaması bekleniyor...',
    'gameYourTurn': 'Sıra sende',
    'gameOpponentTurn': 'Rakibin sırası',
    'gameOver': 'Oyun Bitti',
    'gameConnectionLost': 'Bağlantı kesildi',
    'gameOpponent': 'Rakip',
    'gameYou': 'Sen',
    'rateLink': 'Puan ver',
    'followLink': 'Instagram',
    'followTitle': 'Oyunu sevdin mi? Bizi takip et!',
    'followBody': 'Tamamen ücretsiz, reklam da yok. Destek olmak istersen bizi Instagram\'da takip et, yeni bulmacalar da orada.',
    'followButton': 'Instagram\'da takip et',
    'followLater': 'Şimdi değil',
    'usageLink': 'Kullanım verisi',
    'usageTitle': 'Oyunu geliştirmemize yardım eder misin?',
    'usageBody': 'Oyunun bitip bitmediği ya da bağlantının kurulup kurulamadığı gibi kullanım verilerini toplayabilir miyiz? Bunlar rastgele bir kimlikle Google Analytics\'e gider, adın asla gitmez. Oyun iki durumda da aynı çalışır, kararını ana ekrandan değiştirebilirsin.',
    'usageYes': 'İzin ver',
    'usageNo': 'İzin verme',
    'usagePolicy': 'Gizlilik politikası',
  },
};
