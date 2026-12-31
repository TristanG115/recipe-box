"""Who a recipe came from, the way people wrote it on their own recipes: "Came from: Ann Smith", a name under the title, or a name at the end.
Only ever suggests. The screen shows it beside the original, and a line that says more than a name is kept in the notes."""
import re

# common first names. The ones that are also food or part of a dish, such as Rosemary or Joe, only count after a word such as "from".
FIRST = set('''aaron abby abigail ada adam addie adele adeline agnes aileen al alan albert alec alex alexander alexandra alexis alfred alice alicia alison allan allen allison alma alvin alyssa amanda amber amelia amy ana andrea andrew andy angel angela angelina angie anita ann anna anne annette annie anthony antonio april arlene arnold art arthur ashley audrey barb barbara barney barry beatrice becky belinda ben benjamin bernadette bernard bernice bert bertha bess bessie beth bethany betsy bettie betty beulah beverly bev bill billie billy blanche bob bobbie bobby bonnie brad bradley brandon brenda brent brett brian bridget brittany bruce bryan caitlin calvin cameron camille candace cara carl carla carlos carmen carol carole caroline carolyn carrie catherine cathy cecelia cecil cecilia celeste celia chad charlene charles charlie chelsea cheryl chester chloe chris christa christian christie christina christine christopher christy chuck cindy claire clara clarence claudia clayton clifford clyde colleen connie constance cora corey courtney craig cristina crystal curtis cynthia daisy dale dan dana daniel danielle danny darlene darrell daryl dave david dawn dean deanna deb debbie deborah debra dee delia della delores denise dennis derek diana diane dianne dixie dolores don donald donna dora doreen doris dorothy dot dottie doug douglas duane dustin earl ed eddie edgar edith edna edward edwin eileen elaine eleanor elena eliza elizabeth ella ellen elmer eloise elsie emily emma eric erica erik erin erma ernest ernestine esther ethan ethel eugene eunice eva evan evelyn faith faye felicia fern florence frances francis frank fran franklin fred freda frederick gail gary gayle gene geneva genevieve geoff george georgia gerald geraldine gertrude gilbert gina gladys glen glenda glenn gloria gordon grace greg gregory greta gretchen gwen hannah harold harriet harry harvey hattie hazel heather heidi helen helena henrietta henry herbert herman hilda holly howard hugh ian ida ina inez ingrid irene iris irma isaac isabel isabelle ivan jackie jacob jacqueline jake james jamie jan jane janet janice janie jason jay jean jeanette jeanne jeff jeffery jeffrey jen jenna jennie jennifer jenny jeremy jerome jerry jesse jessica jessie jill jim jimmy jo joan joann joanna joanne jodi jody joel john jon jonathan jordan jose joseph josephine josh joshua joy joyce juan juanita judith judy julia julian julie june justin kaitlyn karen karl karla kate katherine kathleen kathryn kathy katie katrina kay kayla keith kelly ken kendra kenneth kent kerry kevin kim kimberly kirk kris krista kristen kristin kristina kurt kyle lana larry laura lauren laurie laverne lawrence leah lee leigh lela lena leo leon leona leonard leroy leslie lester leticia lewis lila lillian lillie linda lindsay lindsey lisa lois lola lonnie lora loretta lori lorraine louis louise lucas lucille lucy luis luke lula lydia lyle lynda lynn lynne mabel madeline madge mae maggie marc marcia marcy margaret margarita marge margie marguerite maria marian marianne marie marilyn marion marjorie mark marlene marsha marshall martha martin marty marvin mary maryann matt matthew mattie maude maureen maurice max maxine megan melanie melinda melissa melvin mercedes meredith michael michele michelle mickey miguel mike mildred milton mindy minnie miriam misty molly monica muriel myra myrtle nadine nancy naomi natalie natasha nathan neal neil nell nellie nettie nicholas nick nicole nina noah nora norma norman ollie opal ora oscar pam pamela pat patricia patrick patsy patti patty paul paula pauline pearl peggy penny pete peter phil philip phillip phyllis polly priscilla rachel ralph ramona randall randy ray raymond rebecca regina rene renee rhonda ricardo richard rick ricky rita rob robert roberta robin robyn rochelle rodney roger roland ron ronald rosa rosalie rosalind rosanne rose rosemarie rosie ross roxanne roy ruby russell ruth ryan sabrina sally sam samantha samuel sandra sandy sara sarah scott sean seth shannon shari sharon shaun shawn sheila shelby shelley shelly sheri sherri sherrie sheryl shirley sidney sonia sonja sonya sophia sophie stacey stacy stan stanley stella stephanie stephen steve steven stuart sue susan susie suzanne sybil sylvia tamara tami tammy tanya tara ted teresa terri terry thelma theodore theresa thomas tiffany tim timothy tina todd tom tommy toni tony tonya tracey traci tracy travis trisha trudy tyler valerie vanessa velma vera verna vernon veronica vicki vickie vicky victor victoria vince vincent viola violet virgil virginia vivian wade wallace walter wanda warren wayne wendell wendy wesley wilbur wilhelmina willard william willie wilma winifred yolanda yvette yvonne zachary zelda'''.split())
KIN = {'grandma', 'grandmother', 'granny', 'gram', 'grammy', 'gramma', 'nana', 'nanna', 'nonna', 'oma', 'opa', 'grandpa', 'grandfather', 'granddad', 'grandad', 'mom', 'momma', 'mama', 'mother', 'mum', 'dad', 'daddy', 'father', 'aunt', 'auntie', 'aunty', 'uncle', 'cousin', 'sister', 'brother', 'mrs', 'mr', 'ms', 'miss', 'dr', 'pastor', 'neighbor'}
# a line with one of these words is about food or cooking, whatever else is in it
FOOD = set('''apple apples bacon bake baked baking banana barley bars basil batter bean beans beef bisque biscuits boil bowl box bread brown brownies burgers butter cake cakes can candy caramel casserole celery cheese cherry chicken chili chips chocolate chop chops chowder cinnamon clove cobbler coffee cold cookie cookies cooking cool corn cornbread cover cream crisp crust cups cup curry custard dessert dinner dip dough dozen dressing dry easy egg eggs filling fish flour freezer fresh fried frosting frozen fruit fry fudge garlic ginger glaze good gravy ground ham heat holiday honey hot ice icing italian jack jam jelly juice lamb leaves lemon lime loaf low macaroni meat meatballs meatloaf milk mix muffins mushroom mushrooms noodles nut nuts oatmeal oil olive onion onions orange oven pan pancakes pasta peanut pepper pickles pie pies pizza pork pot potato potatoes powder pudding pumpkin punch quick recipe recipes relish rice roast roll rolls root rub salad salsa salt sauce sausage scratch serve shrimp side slow smoke soup sour special spice spinach sprigs squash steak stew stir stock stove strawberry stuffing style sugar supper sweet table taco tacos tea toast to together tomato tomatoes topping tuna turkey vanilla vegetable vegetables warm water winter summer spring fall wine yeast yogurt zucchini hand minutes hours'''.split())
SMALL = {'and', '&', 'of', 'the', 'de', 'la', 'van', 'von', 'der', 'du', 'st', 'or'}
MONTHS = 'jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?'
WHEN = re.compile(rf'(?i)\b(?:(?:{MONTHS})\.?(?:\s+\d{{1,2}}(?:st|nd|rd|th)?)?,?\s+(?:1[89]|20)\d\d|\d{{1,2}}[/-]\d{{1,2}}[/-](?:(?:1[89]|20)\d\d|\d\d)|(?:1[89]|20)\d\d)\b')
LABEL = (r'(?:(?:(?:this|the)\s+)?(?:recipe\s+)?(?:came|comes)\s+from|(?:(?:this|the)\s+)?(?:recipe\s+)?(?:was\s+)?(?:contributed|submitted|shared|given(?:\s+to\s+(?:me|us))?|handed\s+down|passed\s+down|sent(?:\s+in)?|provided|written)\s+(?:by|from)'
         r'|from\s+the\s+(?:kitchen|recipe\s+box|recipes?|files?)\s+of|(?:with\s+)?(?:courtesy|compliments)\s+of|recipe\s+(?:by|from|of)|(?:i\s+)?got\s+(?:it|this|this\s+recipe|the\s+recipe)\s+from|thanks\s+to|(?:recipe\s+)?(?:source|author|contributor|submitted|origin)(?=\W*[:=\-–])|(?:from|by)(?=\W*[:=]))')
STRONG = re.compile(rf'(?i)^[\W_]*{LABEL}[\s)\]:=.\-–]*(.*)$'); WEAK = re.compile(r'(?i)^[\W_]*(?:from|by)\s+(.*)$')
LOVE = re.compile(r"(?i)(?:^|[.!?,]\s+)(?:with\s+|much\s+|lots of\s+)?(?:love|xoxo|hugs)\s*[,!]?\s+([^\W\d_]+(?:\s[^\W\d_]+)?)\W*$")
INSIDE = re.compile(rf'(?i)(?:^|[.;!]\s+){LABEL}[\s)\]:=.\-–]*(.*)$')
TITLE_END = re.compile(rf'(?i)^(.{{3,}}?)(?:\s*[(\[–—-]+\s*|\s+)(?:{LABEL}|from|by)[\s:=.\-–]+(.{{2,50}}?)\W*$'); TITLE_TAIL = re.compile(r'^(.{3,}?)(?:\s*[(\[]\s*(.{2,40}?)\s*[)\]]|\s+[–—-]+\s+(.{2,40}?))\s*$')
OWN = re.compile(r"(?i)^((?:[a-z]+\.?\s+)?[a-z]+)['’`]s\s+\S")
SITE = re.compile(r'(?i)^\W*(?:https?://)?((?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|org|net|ca|co\.uk)(?:/\S*)?)\W*$')
SERVES = re.compile(r'(?i)^(?:serves|servings?|yields?|makes)\s*:?\s*(\d+(?:\s*(?:-|–|to)\s*\d+)?)\b(?=.{25,}$)')
FACTS = re.compile(r'(?i)^\W*(?:(?:calories|sodium|fat|protein|carb\w*|fiber|cholesterol)\s*:?\s*[\d.]+\s*(?:k?cal|m?g)?\b.*(?:\b(?:fat|protein|carb\w*|fiber|sugar|sodium)\b|\d\s*mg\b).*|serving size\s*:?\s*\d.*[a-z].*|(?:calories|sodium|protein|carb\w*|fiber|cholesterol|saturated fat)\s*:\s*[\d.]+.{0,40})$')
TIME = re.compile(r'(?i)^\W*(total|ready in|prep(?:aration)?|cook(?:ing)?|baking|active)(?:\s+time)?\s*:?\s+((?:about\s+)?\d+\s*(?:-\s*\d+\s*)?(?:h(?:ou)?rs?|min(?:ute)?s?)\b\.?(?:\s*(?:and\s+)?\d+\s*min(?:ute)?s?\.?)?)\W*$')

def _case(w): return re.sub(r"[^\W\d_]+(?:['’][^\W\d_]+)?", lambda m: m[0][:1].upper() + m[0][1:].lower(), w)
def nice(v):
    """MARIAN HOLT and marian holt become Marian Holt. McDonald stays as it is."""
    if v.isupper() or v.islower(): v = ' '.join(w.lower() if w.lower() in SMALL else _case(w) for w in v.split())
    return v[:1].upper() + v[1:]
_WORD = re.compile(r"[^\W\d_][\w'’.\-]*|&")
def lead(v):
    """The name that a piece of text begins with, and whether anything else follows it."""
    v = re.sub(r'^(?:my|our)\s+', '', v.strip(' \t"“”*_'), flags=re.I); T = v.split(); low = v.islower(); n = 0
    for w in T:
        x = w.strip('(),;:"“”!'); plain = x.lower().rstrip('.')
        if not _WORD.fullmatch(x) or plain in FOOD or not (low or x[0].isupper() or plain in SMALL): break
        if n and plain in ('who', 'when', 'where', 'she', 'he', 'in', 'on', 'at'): break
        n += 1
        if w[-1] in ',;:!)' or w[-1] == '.' and len(plain) > 3: break
    while n and T[n - 1].strip('(),;:"').lower() in SMALL: n -= 1
    if not n or T[0].strip('(').lower() in SMALL: return '', v
    return nice(' '.join(T[:n]).strip('(),;:"“”!') if len(T[n - 1].rstrip('.')) < 4 else ' '.join(T[:n]).strip('(),;:"“”!.')), ' '.join(T[n:])
def known(v): w = re.findall(r"[^\W\d_]+", v.lower()); return bool(w) and (w[0] in FIRST or w[0] in KIN)

def bare(s, alone=True):
    """A line with nothing but a name on it."""
    t = s.strip(' \t()[]"“”*_~-–—=.,'); dash = bool(re.match(r'\s*[-–—~]', s))
    if re.search(r"(?i)['’]s\s+\w", t): return ''             # Mom's Goulash is a dish
    if not 2 < len(t) < 45 or WHEN.sub('', t).strip(' ,') != t and not known(t): return ''
    who, rest = lead(WHEN.sub('', t).strip(' ,()')); w = who.split()
    if rest or not known(who) or len(w) > 5: return ''
    return who if len(w) > 1 or dash or alone or w[0].lower() in KIN else ''
def credit(s):
    """(who, when, is there more on the line) or None. Only for a line that says where the recipe came from."""
    if len(s) > 160: return None
    m = STRONG.match(s); strong = bool(m)
    if not m: m = WEAK.match(s)
    if not m or not m[1].strip(): return None
    d = WHEN.search(m[1]); who, rest = lead(m[1][:d.start()].rstrip(' ,(-') + m[1][d.end():] if d else m[1])
    if not strong and (rest or not who or len(who.split()) < 2 and not known(who) or not known(who) and len(who.split()) > 4): return None
    if not who and not strong: return None
    return who if len(who.split()) < 7 else '', d[0] if d else '', bool(rest.strip(' .,)!'))

def take(lines, title=''):
    """Takes the lines that say who and when out of a recipe. Returns the other lines and what was found."""
    got = {'author': '', 'made': '', 'title': '', 'web': '', 'servings': '', 'time': '', 'nutrition': '', 'notes': []}; L = list(lines); full = [k for k, l in enumerate(L) if l.strip()]
    def put(who, when, line, more=False):
        extra = more or who and got['author'] and who != got['author'] or not who and not when
        if who and not got['author']: got['author'] = who
        if when and not got['made']: got['made'] = when
        if extra: got['notes'].append(line.strip())
    import rparser as P
    amounts = [k for k in full if P.is_ingredient(P.fracs(L[k].strip()))]; first = amounts[0] if amounts else len(L); last = amounts[-1] if amounts else -1; tail = [k for k in full if k > last][-3:]
    names = [k for k in full if k < first and not credit(L[k])]      # the first line is the name of the dish, unless it is the name of a person and another one follows
    head = names[0] if names else -1; named = bool(title)
    if head >= 0 and not named and len(names) > 1 and bare(L[head], False) and not bare(L[names[1]]): put(bare(L[head]), '', L[head]); L[head] = ''; head = names[1]
    spans = []
    for k in full:
        s = L[k].strip()
        if not s or k == head and not named: continue
        c = credit(s)
        if c: put(*c[:2], s, c[2]); L[k] = ''; continue
        m = SITE.match(s)
        if m: got['web'] = got['web'] or 'https://' + m[1]; L[k] = ''; continue
        if FACTS.match(s): got['nutrition'] += (' ' if got['nutrition'] else '') + s; L[k] = ''; continue
        m = TIME.match(s)
        if m:
            if m[1].lower() in ('total', 'ready in'): got['time'] = m[2]
            else: spans.append((s, m[2].strip() + ' to ' + ('prepare' if m[1][0] in 'pP' else 'bake' if m[1][0] in 'bB' else 'cook')))
            L[k] = ''; continue
        m = SERVES.match(s)
        if m: got['servings'] = m[1]; got['notes'].append(s); L[k] = ''; continue
        if k < first or k in tail:
            w = bare(s)
            if w: d = WHEN.search(s); put(w, d[0] if d else '', s); L[k] = ''; continue
        m = LOVE.search(s)
        if m and known(m[1]): put(nice(m[1]), '', s); L[k] = s[:m.start() + 1].strip() if m.start() else ''; continue
        m = INSIDE.search(s)
        if m and not got['author']:
            w = lead(m[1])[0]
            if w: got['author'] = w
    if got['time']: got['notes'] += [s for s, _ in spans]
    else: got['time'] = ', '.join(x for _, x in spans)
    t = title or (L[head].strip() if head >= 0 else '')
    t2, w = of_title(t)
    if w and not got['author']: got['author'] = w
    if t2 != t:
        got['title'] = P.nice(t2)
        if not named and head >= 0: L[head] = t2
    return L, got
def of_title(t):
    """'Plain Cake (Ann Smith)' is Plain Cake, from Ann Smith. 'Aunt Bea's Cake' keeps its name."""
    m = TITLE_END.match(t)
    if m:
        w, rest = lead(m[2])
        if w and not rest and known(w): return m[1].strip(' -–—(,'), w
    m = TITLE_TAIL.match(t)
    if m and bare(m[2] or m[3]) and (len((m[2] or m[3]).split()) > 1): return m[1].strip(' -–—(,'), bare(m[2] or m[3])
    m = OWN.match(t)
    if m:
        w = m[1].split(); f = w[0].lower().rstrip('.')
        if not any(x.lower() in FOOD for x in w) and (f in KIN or f in FIRST): return t, nice(m[1])
    return t, ''

# ---- the way people lay out their own recipes ----
_ING = re.compile(r'(?i)^\W*ingr[a-z]{4,9}\W*$'); _DIR = re.compile(r'(?i)^\W*(?:(?:cooking|baking|mixing)(?:\s+(?:directions?|instructions?|steps))?|to (?:make|prepare|cook)|how to (?:make|prepare|cook)(?: it)?|what to do|assembly)\W*$')
_PART = re.compile(r'(?i)^\W*(?:for (?:the )?)?(?:[a-z]+ )?(?:sauce|dressing|topping|frosting|icing|glaze|filling|crust|dough|batter|marinade|gravy|rub)\W*$')
_EACH = re.compile(r'(?i)^(?:mix|combine|take|use)?\s*(\d[\d /.-]*)\s*([a-z]+)\.?\s+(each(?: of)?(?: the following)?|of each|(?:each )?(drained|chopped|sliced|diced|melted)(?: each)?)\s*(?:of)?\s*:?$')
def tidy(lines):
    """Headings that mean Ingredients or Directions, and one amount for a whole group ("1 cup each"), in the words that the reader knows."""
    import rparser as P
    lines = [re.sub(r'^\s*[-–+•*·]\s*(?=[\d½¼¾⅓⅔⅛])', '', l) for l in lines]; L = [P.fracs(l.strip()) for l in lines]; out = []; k = 0; wide = max(map(len, L), default=0); do = False
    ends = lambda s: not s or s[-1] in '.!?:;,)'      # "simple" and "ingredients." is one sentence, not a heading
    for n in range(1, len(L)):
        if L[n] == 'ingredients.' and not ends(L[n - 1]): L[n - 1] += ' ' + L[n]; lines[n - 1] = L[n - 1]; L[n] = lines[n] = ''
    amount = lambda s: P.is_ingredient(s); any_ = any(P.HEAD_ING.match(s) or _ING.match(s) for s in L); began = False
    wrapped = sum(len(x) > .82 * wide for x in L) > 2; A = [len(x) for x in L if amount(x)]; col = max(A, default=0); narrow = sum(x > .8 * col for x in A) > 2 and col < 50; listed = False
    J = []                                                 # an ingredient that goes on in the next line of a narrow column
    for x, l in zip(L, lines):
        p = J[-1][0] if J else ''
        if p and x and amount(p) and not P.HEAD_DIR.match(x) and not P.HEAD_NOTE.match(x) and not _DIR.match(x) and not x.endswith(':') and len(p) + len(x) < 108 and (re.search(r'(?i)\b(?:with|and|or|the|of|on|for)-?$', p) or not amount(x) and not P.VERBS.match(x) and (x[0] == '(' or x[0].islower() and (p[-1] in ',-' or narrow and len(p.rsplit('\0', 1)[-1]) + len(x.split()[0]) >= col - 3))):
            t = p + ('' if p[-1] == '-' and p[-2:-1].isalpha() and not p.lower().endswith('and-') else ' ') + x; J[-1] = (t, t); continue
        J.append((x, l))
    L = [x for x, _ in J]; lines = [l for _, l in J]
    while k < len(L):
        s = L[k]; nxt = [x for x in L[k + 1:k + 6] if x][:3]; m = _EACH.match(s)
        if m and P.unit_of(m[2]):
            G = []; j = k + 1
            while j < len(L) and (not L[j] or len(L[j]) < 40 and not re.match(r'\d', L[j]) and not P.VERBS.match(L[j]) and not L[j].endswith(('.', '!', ':')) and not _PART.match(L[j]) and not P.HEAD_DIR.match(L[j])):
                if L[j]: G.append(L[j])
                j += 1
            if len(G) > 1:
                if not any_ and not began: out.append('Ingredients')
                out += [f"{m[1].strip()} {m[2].lower()} {g[:1].lower() + g[1:]}{', ' + m[4].lower() if m[4] else ''}" for g in G]; began = True; k = j; continue
        if listed and not do and re.match(r'(?i)use\s+\d', s): s = L[k] = re.sub(r'(?i)^use\s+', '', s); lines[k] = s
        if _ING.match(s): out.append('Ingredients'); began = listed = True
        elif _DIR.match(s) and began: out.append('Directions'); do = True
        elif _PART.match(s) and began and sum(map(amount, nxt)) > 1: out += ['Ingredients', s.rstrip(' :') + ':']
        else:
            # someone pressed Enter here: the next word still had room on this line, and it starts with a capital letter
            w = L[k - 1] if k else ''; do = do or bool(P.HEAD_DIR.match(s))
            if began and w and not ends(w) and s[:1].isupper() and not amount(w) and not amount(s) and (not wrapped or len(w) + len(s.split()[0]) < wide) and (do or P.VERBS.match(w) or P.VERBS.match(s)): out.append('')
            out.append(lines[k]); began = began or amount(s)
        k += 1
    return out
# every sign can be matched in one way only. With more ways, a photo with 30 digits in its name took hours, and all of Recipe Box stood still
CAMERA = re.compile(r'(?i)^(?:img|dsc[^\W\d_a]?|pxl|image|picture|photo|scan(?:ned)?|screen ?shot|document|doc|untitled|file|page|new|copy(?: of)?|received|fb|recipes?|adobe|microsoft|word|the|a|jpe?g|png|pdf|[\d\W_])+$')
def named(name):
    """The name of a file as the name of a dish. Empty when a camera or a scanner made it up."""
    import rparser as P
    t = re.sub(r'\s+', ' ', re.sub(r'[_\s]+|(?<=\w)-(?=\w)', ' ', name)).strip(' -.'); t = re.sub(r'(?i)^copy of\s+|\s*\(\d+\)$|\s*-?\s*copy$', '', t)
    if not re.search(r'[^\W\d_]{3}', t) or CAMERA.match(t): return ''
    t = re.sub(r'(?i)(?<=\w)\s+recipe$', '', t); return ' '.join(w if n and w in SMALL else w[:1].upper() + w[1:] for n, w in enumerate(t.split())) if t.islower() else P.nice(t)
def fill(r, got):
    """Puts what was found into the recipe. What it already says stays."""
    for k in ('author', 'made', 'servings', 'nutrition', 'time'):
        if got[k] and not r.get(k): r[k] = got[k]
    if got['web'] and not r.get('web'): r['web'] = got['web']
    if got['title']: r['title'] = got['title']
    if got['notes']: r['notes'] = '\n'.join(x for x in [r.get('notes', '')] + got['notes'] if x)
    return r

def front(r, lines):
    """What someone wrote above the list, such as where the recipe comes from, is a note at the start and not the first direction."""
    import rparser as P
    k = next((k for k, l in enumerate(lines) if P.is_ingredient(P.fracs(l.strip(' \t-–+•*·')))), 0); top = P.norm_(' '.join(lines[:k])); out = []
    while len(r['steps']) > 1 and len(r['steps'][0]) > 30 and P.norm_(r['steps'][0]) in top and not P.VERBS.match(r['steps'][0]): out.append(r['steps'].pop(0))
    if out and not r.get('intro'): r['intro'] = '\n'.join(out)
    elif out: r['steps'][:0] = out
    return r

_KINDS = [(re.compile(r'(?i)\b(?:' + a + r')\b'), t, k) for a, t, k in (
    ("shepherd'?s pie|meat ?loa(?:f|ves)|pot roast|beef stroganoff|sloppy joes?|meat ?balls?|hamburgers?|burgers?|brisket|steaks?|cottage pie|swiss steak|beef \\w+$", 'Main dish', 'Beef'), ('pot ?pies?|chicken (?:pie|enchiladas?)', 'Main dish', 'Chicken'), ('ice cream|sherbet|sorbet', 'Dessert', 'Ice cream'), ('cheese ?cakes?', 'Dessert', 'Cheesecake'), ('(?:crab|salmon|fish|tuna) (?:cakes?|patties)', 'Main dish', 'Fish and seafood'), ('pancakes?|waffles?|french toast|crepes?|flapjacks?', 'Breakfast', 'Pancakes and waffles'), ('muffins?', 'Breakfast', 'Muffins'), ('omelets?|omelettes?|quiche|frittata|scrambled eggs?', 'Breakfast', 'Eggs'), ('granola|oatmeal$|porridge', 'Breakfast', 'Oatmeal and cereal'),
    ('pie ?crusts?|pastry(?: dough)?$', 'Dessert', 'Pie crust'), ('frosting|icing|glaze', 'Dessert', 'Frosting'), ('cookies?|snickerdoodles?|biscotti|macaroons?|shortbread', 'Dessert', 'Cookies'), ('brownies?|(?:lemon|pumpkin|date|seven layer|magic|granola|\\w+) bars', 'Dessert', 'Bars and brownies'), ('cobbler|crisp|crumble', 'Dessert', 'Cobbler and crisp'), ('fudge|candy|candies|toffee|brittle|truffles?|caramels?|pralines?|pretzel rods?', 'Dessert', 'Candy'), ('potato salad', 'Salad', 'Potato salad'), ('(?:pasta|macaroni|noodle) salad', 'Salad', 'Pasta salad'), ('fruit salad', 'Salad', 'Fruit salad'), ('cole ?slaw|slaw', 'Salad', 'Slaw'), ('salad dressing|dressing|vinaigrette', 'Sauce', 'Dressing'), ('salads?', 'Salad', ''),
    ('chili', 'Soup', 'Chili'), ('chowder', 'Soup', 'Chowder'), ('stew', 'Soup', 'Stew'), ('soups?|bisque|gumbo', 'Soup', ''), ('(?:chex|snack|trail|party) mix', 'Appetizer', 'Snack mix'), ('dips?|hummus|guacamole', 'Appetizer', 'Dip'), ('cheese ?balls?|cheese (?:spread|log)', 'Appetizer', 'Cheese'), ('egg rolls?|egg roles?|deviled eggs|wings|sliders|lettuce wraps?|pinwheels', 'Appetizer', 'Finger food'), ('salsa', 'Sauce', 'Salsa'), ('(?:barbecue|bbq|barbeque) sauce', 'Sauce', 'Barbecue sauce'), ('gravy', 'Sauce', 'Gravy'), ('marinade', 'Sauce', 'Marinade'), ('rub|seasoning(?: mix)?', 'Sauce', 'Seasoning'), ('jams?|jell(?:y|ies)|preserves|marmalade', 'Canning', 'Jam and jelly'), ('pickles?|pickled \\w+', 'Canning', 'Pickles'), ('relish|chutney', 'Canning', 'Relish'), ('pesto|sauce', 'Sauce', ''),
    ('(?:green bean|bean|broccoli|corn|squash|zucchini|vegetable|spinach|cauliflower|carrot|sweet potato|asparagus) casserole|corn pudding', 'Side dish', 'Vegetables'), ('hash ?brown casserole|(?:mashed|scalloped|baked|roasted|fried|cheesy|au gratin) potatoes|potatoes', 'Side dish', 'Potatoes'), ('baked beans|green beans', 'Side dish', 'Beans'), ('stuffing$', 'Side dish', 'Stuffing'), ('fried rice|rice pilaf|pilaf|risotto', 'Side dish', 'Rice and grains'), ('(?:banana|zucchini|pumpkin|beer|corn|soda|quick) ?bread', 'Bread', 'Quick bread'), ('biscuits?|scones?', 'Bread', 'Biscuits'), ('(?:cinnamon|dinner|yeast|sweet|crescent)? ?rolls', 'Bread', 'Rolls'), ('bread|bagels?|focaccia', 'Bread', ''), ('cup ?cakes?|cakes?|torte', 'Dessert', 'Cake'), ('pizzas?', 'Main dish', 'Pizza'), ('pies?', 'Dessert', 'Pie'), ('puddings?|custard|mousse', 'Dessert', 'Pudding'), ('punch', 'Drink', 'Punch'), ('smoothies?|milk ?shakes?', 'Drink', 'Smoothie'), ('margaritas?|cocktail$|martinis?|sangria', 'Drink', 'Cocktail'), ('hot chocolate|hot cocoa|cider|coffee$', 'Drink', 'Hot drink'),
    ('lasagn[ae]|spaghetti|pasta|macaroni|mac (?:and|&|n) cheese|fettuccine|alfredo|ravioli|manicotti', 'Main dish', 'Pasta'), ('chicken', 'Main dish', 'Chicken'), ('turkey', 'Main dish', 'Turkey'), ('pork|ham|ribs|bacon', 'Main dish', 'Pork'), ('beef', 'Main dish', 'Beef'), ('fish|salmon|tuna|tilapia|cod|halibut|shrimp|crab|lobster|scallops', 'Main dish', 'Fish and seafood'), ('casserole', 'Main dish', 'Casserole'))]
_LIST = {}
def kind(title, folder=''):
    """The type and the kind of dish, when the name says it clearly. A folder such as Desserts says the type."""
    if not _LIST:
        import rparser as P
        P.sort_type({'category': 'x', 'sub': ''}); _LIST.update({**{t: t for t in P._types['types']}, **P._types['also']}); _LIST.update({P._key(k): v for k, v in list(_LIST.items())}); _LIST.pop('Holiday', None)
    import rparser as P
    t = next((_LIST[k] for w in (folder, *re.split(r'(?i)\W+and\W+|\W*&\W*|,', folder)) if w and (k := P._key(w)) in _LIST), ''); a, b = next(((x, y) for p, x, y in _KINDS if p.search(title)), ('', ''))
    return (t, b if a == t else '') if t else (a, b)
