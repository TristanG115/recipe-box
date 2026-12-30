"""Writes files the way The Recipe Processor did, with made-up recipes. It is a program from 1990 to about 2010:
the DOS and Windows versions each kept a folder of numbered records, and could export and back up."""
import os, struct

SOUP = ('BARLEY SOUP', 'SOUPS', 'WINTER', 6, [('1 1/2', 'cup', 'Pearl barley'), ('2', 'each', 'Carrots, sliced'), ('_______', 'each', 'Salt to taste'), ('', '******', 'FOR THE TOP'), ('3', 'tbsp', 'Parsley, chopped')],
        ['Rinse the barley. Cook it in 2 quarts of water for 40', 'minutes, then add the carrots.', '', 'Stir in the salt and sprinkle with parsley.'])
CAKE = ("AUNT NELL'S PLUM CAKE", 'CAKES', '', 12, [('2', 'cup', 'Flour'), ('3/4', 'cup', 'Sugar'), ('10', 'each', 'Plums, halved')],
        ['1. Mix flour and sugar.', '2. Press the plums into the dough.', '3. Bake at 350 degrees for 45 minutes.'])
ROLLS = ('POTATO ROLLS', 'BREADS', '', 24, [('1', 'cup', 'Mashed potatoes'), ('4', 'cup', 'Flour'), ('1', 'pack', 'Yeast')], ['Mix it all and knead well.', 'Let rise, shape into rolls and bake until brown.'])
ALL = [SOUP, CAKE, ROLLS]

def put(d, n, b):
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, n), 'wb') as f: f.write(b)

def dos(d, recipes=ALL, gone=()):
    """NAMES.RP is text. The rest are records of a fixed size, where what was there before shines through behind a shorter text."""
    names = index = ing = ins = b''; ni = ns = 0
    pad = lambda t, n: t.encode('cp437')[:n].ljust(n)
    for k, (t, c, _, serves, I, S) in enumerate(recipes):
        a = list(range(ni, ni + len(I))); b = list(range(ns, ns + len(S))); ni += len(I); ns += len(S)
        for m, u, i in I: ing += b'\x07' + pad(m, 7) + b'\x06' + pad(u, 6) + b'\x1e' + pad(i, 30)
        for s in S: ins += bytes([len(s)]) + (s.encode('cp437') + b'left from an older recipe that was longer than this one ' * 2)[:75]
        n = (0, 0) if k in gone else (len(a), len(b))
        index += struct.pack('<115H', n[0], *(a + [777] * 48)[:48], n[1], *(b + [777] * 65)[:65])
        names += pad(t, 40) + b'\r\n' + pad(c, 10) + b'\r\n' + str(serves).encode() + b'\r\n'
    for n, b in (('NAMES.RP', names), ('INDEX.RP', index), ('INGRED.RP', ing), ('INSTR.RP', ins), ('POINTERS.RP', b'1\r\n2\r\n3\r\n'), ('INITIAL.RPD', b'Your Name\r\n48\r\n65\r\n')): put(d, n, b)

def windows(d, recipes=ALL, end='rpw'):
    index = ptr = ing = text = b''; pad = lambda t, n: t.encode('cp1252')[:n].ljust(n)
    for k, (t, c, sub, serves, I, S) in enumerate(recipes):
        a = [len(ing) // 65 + 1 + i for i in range(len(I))]
        for m, u, i in I: ing += pad(f'{m}\t{u}\t{i}', 65)
        s = ('Recipe Date:  4/10/1993 ' + '\r\n'.join(S)).encode('cp1252'); s = s.ljust(-(-len(s) // 100) * 100); b = [len(text) // 100 + 1 + i for i in range(len(s) // 100)]; text += s
        ptr += struct.pack('<111i', len(a), *(a + [0] * 48)[:48], len(b), *(b + [0] * 61)[:61])
        index += pad(t, 40) + struct.pack('<H', k + 1) + pad(c, 25) + pad(sub, 25) + struct.pack('<Hi', 0, serves)
    index = b''.join(sorted(index[i:i + 98] for i in range(0, len(index), 98)))      # by name, so it is not in the order of the other files
    for n, b in (('index', index), ('pointers', ptr), ('ingred', ing), ('direct', text), ('cat', b'"SOUPS"\r\n')): put(d, f'{n}.{end}', b)

def page(recipes=ALL):
    """The backup the program made when it closed, and its web pages."""
    o = '<HTML>\r\n<HEAD>\r\n<!-- Created by The Recipe Processor 2000 v 4.0 -->\r\n</HEAD>\r\n<BODY>\r\n'
    for t, c, sub, serves, I, S in recipes:
        o += f'<H2>{t}</H2>\r\n<P>Category: {c}<BR>\r\nSub Category: {sub}<BR>\r\nServes: {serves}<BR>\r\n<P><B>INGREDIENTS:</B>\r\n<TABLE WIDTH=85%  CELLSPACING=0>\r\n'
        o += ''.join(f'<TR><TD WIDTH=12%>{m}<TD WIDTH=12%>{u}<TD WIDTH=76%>{i}\r\n' for m, u, i in I) + '</TABLE>\r\n<P><B>DIRECTIONS:</B><BR>\r\n' + '<BR>\r\n'.join(S) + '<BR>\r\n' + '-' * 98 + '<BR>\r\n'
    return (o + '</BODY></HTML>\r\n').encode('cp1252')

def export(recipes=ALL):
    U = {'cup': 'c ', 'tbsp': 'T ', 'each': 'ea', 'pack': 'pk'}; o = ''
    for t, c, _, serves, I, S in recipes:
        o += f'---------- Recipe via The Recipe Processor v2.9\r\n\r\n      Title: {t}\r\n Categories: {c.title()}\r\n   Servings:  {serves}\r\n\r\n' + ''.join(f'{m.strip("_"):>7} {U.get(u, "  ")} {i}\r\n' for m, u, i in I if '*' not in u) + '\r\n' + ''.join(f'  {s}\r\n' for s in S) + '\r\n-----\r\n\r\n'
    return o.encode('cp437')
