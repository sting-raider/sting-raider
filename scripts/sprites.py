"""Hand-drawn fan-art pixel sprites of the Undertale/Deltarune cast. Rows are the left half; the right half is mirrored."""


def cast(palette, body, stand, lift):
    """-> (palette, body rows, leg frame A, leg frame B); the walk cycle lifts one foot, then the other."""
    assert len({len(r) for r in body + stand + lift}) == 1 and len(stand) == len(lift), palette
    assert set(''.join(body + stand + lift)) <= set(palette) | {'.'}, palette
    pair = lambda left, right: [l + r[::-1] for l, r in zip(left, right)]
    return palette, pair(body, body), pair(lift, stand), pair(stand, lift)


SPRITES = {
    # Frisk: bob cut, closed eyes, striped sweater.
    'kid': cast({'h': '#7a4a24', 's': '#ffd35c', 'k': '#2a1a0c', 'b': '#4a6bf0', 'm': '#e45ad8', 'p': '#3246a8', 'o': '#8a4a22'},
                ['......hhhh', '....hhhhhh', '...hhhhhhh', '..hhhhhhhh', '..hhhhhhhh', '.hhhhhhhhh', '.hhhhhhhhs', '.hhhhhssss',
                 '.hhhssssss', '.hhsssssss', '.hhskkksss', '.hhsssssss', '..hssssskk', '..hhssssss', '....ssssss', '...bbbbbbb',
                 '..bbbbbbbb', '..bmmmmmmm', '.bbmmmmmmm', '.bbbbbbbbb', '.bbmmmmmmm', '.ssmmmmmmm', '.ssbbbbbbb', '...ppppppp', '...ppppppp'],
                ['....ppp...', '....ooo...', '...oooo...'], ['....ooo...', '...oooo...', '..........']),
    # Sans: wide skull and grin, open blue hoodie, shorts, pink slippers.
    'skeleton': cast({'w': '#ffffff', 'k': '#000000', 'f': '#b9b9c6', 'b': '#3f7be0', 'D': '#234a94', 'd': '#3d3d4c', 'q': '#ff8fc8'},
                     ['.....wwwwwww', '...wwwwwwwww', '..wwwwwwwwww', '.wwwwwwwwwww', '.wwwwwwwwwww', '.wwkkkkwwwww', '.wkkkkkkwwww',
                      '.wkkkwwkwwww', '.wkkkwwkwwwk', '.wwkkkkwwwkk', '.wwwwwwwwwww', '.wkwwwwwwwww', '.wwkkkkkkkkk', '..wwkwwkwwkw',
                      '...wwkkkkkkk', '....wwwwwwww', '..bfffffffww', '.bbbffffffww', 'bbbbbbfffwww', 'bbbbbbbbwwww', 'bbbbbbbbwwww',
                      'bbDbbbbbwwww', 'bbDbDDDbwwww', '.bbbbbbbwwww', '..bbbbbbdddd', '...ddwdddddd', '...ddwdddddd', '...ddwdddd..'],
                     ['....www.....', '..qqqqq.....', '..qqqqq.....'], ['..qqqqq.....', '..qqqqq.....', '............']),
    # Papyrus: long skull, red scarf, battle body, bare spine, red gloves and boots.
    'tall_skeleton': cast({'w': '#ffffff', 'k': '#000000', 'r': '#f0322c', 'R': '#a81c1c', 'y': '#ffc83d', 'b': '#3b6fe0'},
                          ['.....wwwwwww', '....wwwwwwww', '....wwwwwwww', '....wwwwwwww', '....wkkwwwww', '....wkkkkwww', '....wwkkkwww',
                           '....wwwwwwwk', '....wwwwwwwk', '.....wwwwwww', '.....kkkkkkk', '.....wkwwkww', '.....wkwwkww', '.....kkkkkkk',
                           '......wwwwww', '...rrrrrrrrr', '..rrrrrrrrrr', '.wwwRrrrrrrr', 'wwwwwwRRRRRR', 'wwwwwwwwwwww', 'wwwywwwwwwww',
                           '.w.yywwwwwww', '.w..yyyyyyyy', '.w........ww', '.w.......www', '.w........ww', 'rrr..bbbbbbb', 'rrr..yyyyyyy',
                           'rrr..bbbbbbb', '.r....bbbbbb', '......bbb...'],
                          ['......ww....', '......ww....', '......ww....', '....yyyy....', '....rrrr....', '....rrrr....', '...rrrrr....'],
                          ['......ww....', '......ww....', '....yyyy....', '....rrrr....', '....rrrr....', '...rrrrr....', '............']),
    # Toriel: small horns, drooping ears, purple robe with the rune.
    'goat_mom': cast({'c': '#e8d3a0', 'w': '#ffffff', 'k': '#30121c', 'r': '#c0283c', 'g': '#c9c9d4', 'p': '#8a54d0', 'D': '#5d3399'},
                     ['.......c....', '......cc....', '......cc.www', '......cwwwww', '.....wwwwwww', '...wwwwwwwww', '..wwwwwwwwww',
                      '..wwwwwkkwww', '.wwwgwwkrwww', '.wwwgwwwwwww', '.www.wwwwwkk', '.www.wwwwwwk', '.www..wkwwwk', '.www..wwkkkw',
                      '..ww...wwwww', '.....pppwwww', '...ppppppwww', '..pppppppppp', '..pppppppppp', '.pppppppppww', '.pppppwwppww',
                      '.pppppwwwppp', '.ppDpppwwpww', '.ppDppppppww', '.ppDpppppppp', '.ppDpppppppp', '.wwDpppppppp', '.wwDpppppppp',
                      '...ppppppppp', '...ppppDpppp', '...ppppDpppp', '..pppppDpppp', '..pppppDpppp', '..pppppDpppp'],
                     ['..DDDDDDDDDD', '....wwww....', '...wwwww....'], ['..DDDDDDDDDD', '...wwwww....', '............']),
    # Kris (Dark World): hair over the eyes, blue skin, silver armour, pink cape.
    'hero': cast({'h': '#34407e', 'H': '#4d5ca6', 's': '#7be8ee', 'k': '#1b2350', 'm': '#ff4f9a', 'M': '#b52a68', 'a': '#d5dcf0', 'A': '#8e9ac4', 'n': '#4a5590'},
                 ['......hhhh', '...hhhhhhh', '..hhhHHhhh', '.hhhHHhhhh', '.hhhhhhhhh', 'hhhhhhhhhh', '.hhhhhhhhh', 'hhhhhhhhhh',
                  '.hhhhhhhhh', '.hhhhhhhhs', 'hhhshhshss', '.hhsssssss', '.h.ssssskk', '....ssssss', '...mmmmmmm', '..mmmmmmmm',
                  '.maaaMMMMM', '.maaaaaaaa', 'mmnnaaaaaa', 'mmnnaaAAaa', 'mMssaaaaaa', 'mMssAAAAAA', 'mM..nnnnnn', 'mM..nnnnnn'],
                 ['m...nnn...', '....aaa...', '...aaaa...'], ['m...aaa...', '...aaaa...', '..........']),
    # Susie: shaggy hair over the eyes, snout full of teeth, studded jacket.
    'bruiser': cast({'h': '#b03a86', 'H': '#7d2560', 'u': '#a884e0', 'k': '#2a1236', 'y': '#fff3b0', 'j': '#51487c', 'w': '#ffffff', 't': '#2b2740', 'n': '#6a4a94', 'o': '#8a5a3a'},
                    ['....h..hhhhh', '...hhhhhhhhh', '..hhhhhhhhhh', '.hhhhhhhhhhh', '.hhhhhhhhHhh', 'hhhhhHhhhHhh', 'hhhhhHhhhhhh',
                     'hhhhhhhhhhhh', 'hHhhhhhhhhhu', 'hHhhuhhuhuuu', 'hHhuuuuuuuuu', 'hHhuuuuuukuu', 'hHuuuuuuuuuu', 'hHukkkkkkkkk',
                     'hHukyykyykyy', 'hHuukykkykky', 'hHh.uuuuuuuu', 'hHwjjjuuuuuu', 'hwjjjjjjuutt', '.jjjjjjjtttt', '.jjjjjjjtttt',
                     'jjjjjjjjtttt', 'jjj.jjjjtttt', 'jjj.jjjjtttt', 'www.jjjjtttt', 'uuu.wjwjwjwj', 'uuu.nnnnnnnn', '.u..nnnnnnnn'],
                    ['....nnnnn...', '....nnnnn...', '....nnnn....', '...ooooo....', '...ooooo....'],
                    ['....nnnnn...', '....nnnn....', '...ooooo....', '...ooooo....', '............']),
    # Ralsei: tall wizard hat, shadowed face with glasses, pink scarf, heart on the robe.
    'prince': cast({'g': '#3fbf6a', 'G': '#23804a', 'f': '#46465c', 'w': '#ffffff', 'q': '#ff7fbe', 'Q': '#d1498e'},
                   ['..........gg', '.........ggg', '.........ggg', '........gggg', '.......ggggg', '.......ggggg', '......gggggg',
                    '.....ggggggg', '.....GGGGGGG', '..gggggggggg', 'gggggggggggg', '.ggGGGGGGGGG', '....ffffffff', '....fwwwwfff',
                    '....fwffwffw', '....fwwwwfff', '....fqffffff', '.....ffffffQ', '....qqqqqqqq', '...qqqqqqqqq', '...gQQQQQQQQ',
                    '..gggggggggg', '..ggggggwwgg', '.ggggggwwwww', '.gggggggwwww', '.ggGgggggwww', '.ggGggggggww', '.ffGgggggggg',
                    '.ffggggggggg', '...ggggggggg', '..gggggggggg'],
                   ['..GGGGGGGGGG', '....fff.....', '...ffff.....'], ['..GGGGGGGGGG', '...ffff.....', '............']),
}
