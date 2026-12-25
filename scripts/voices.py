"""Every spoken line, who says it and which voices were considered. `python scripts/voices.py` counts them.

A line is (what is said, what it means or "" when it is English, how it is said). The last part becomes an audio tag for the voice model.
"""
EVENTS = {
    "warn": "Warns somebody it does not shoot at yet", "spot": "Sees an enemy", "fire": "Opens fire", "reload": "Reloads", "grenade": "A grenade lands near",
    "flank": "Goes around", "hurt": "Is hit", "down": "A friend dies", "kill": "Killed somebody", "lost": "Lost sight of the enemy", "idle": "Nothing going on", "retreat": "Falls back"}

GROUPS = {
    "longstone": ("Longstone Group", "English", {
        "warn": [("Hold it right there. Who are you with?", "", "firm"), ("Friendly? Then lower that weapon.", "", "firm")],
        "spot": [("Contact, front!", "", "shouting"), ("Eyes on. One hostile.", "", "tense")],
        "fire": [("Engaging!", "", "shouting"), ("Light him up!", "", "shouting")],
        "reload": [("Reloading, cover me!", "", "shouting"), ("Changing mags!", "", "shouting")],
        "grenade": [("Grenade! Move!", "", "shouting"), ("Frag, get down!", "", "shouting")],
        "flank": [("Going left, keep him busy.", "", "tense"), ("I'll swing around.", "", "tense")],
        "hurt": [("I'm hit!", "", "in pain"), ("Took one. Still up.", "", "in pain")],
        "down": [("Man down! Man down!", "", "shouting"), ("We lost one. Stay on it.", "", "angry")],
        "kill": [("Target down.", "", "calm"), ("That's one. Next.", "", "calm")],
        "lost": [("Lost him. Check your corners.", "", "tense"), ("Where'd he go?", "", "tense")],
        "idle": [("They don't pay us enough for this place.", "", "bored"), ("Twelve more days, then home.", "", "tired")],
        "retreat": [("Fall back! Fall back!", "", "shouting"), ("We're done here, move out!", "", "shouting")]}),
    "rubezh": ("Rubezh", "Russian", {
        "warn": [("Стой! Кто идёт?", "Halt! Who goes there?", "firm"), ("Свои? Оружие вниз.", "One of ours? Weapon down.", "firm")],
        "spot": [("Вижу противника!", "I see the enemy!", "shouting"), ("Контакт, прямо!", "Contact, ahead!", "shouting")],
        "fire": [("Огонь!", "Fire!", "shouting"), ("Работаю!", "Engaging!", "shouting")],
        "reload": [("Перезаряжаюсь!", "Reloading!", "shouting"), ("Пустой! Прикрой!", "I'm empty! Cover me!", "shouting")],
        "grenade": [("Граната!", "Grenade!", "shouting"), ("Ложись!", "Get down!", "shouting")],
        "flank": [("Обхожу слева.", "Going around on the left.", "tense"), ("Держи его, я сбоку.", "Hold him, I'm on the side.", "tense")],
        "hurt": [("Я ранен!", "I'm wounded!", "in pain"), ("Зацепило... держусь.", "Got clipped... holding on.", "in pain")],
        "down": [("У нас потери!", "We have losses!", "shouting"), ("Минус один наш. Держать строй!", "One of ours is gone. Hold the line!", "angry")],
        "kill": [("Готов.", "He's done.", "calm"), ("Минус один.", "One less.", "calm")],
        "lost": [("Потерял его. Смотрим.", "Lost him. Keep looking.", "tense"), ("Куда он делся?", "Where did he go?", "tense")],
        "idle": [("Граница никогда не спит.", "The border never sleeps.", "tired"), ("Чаю бы сейчас горячего.", "Some hot tea would be good now.", "tired")],
        "retreat": [("Отходим!", "Pull back!", "shouting"), ("Назад, по одному!", "Back, one at a time!", "shouting")]}),
    "kuroshio": ("Kuroshio", "Japanese, Korean, Mandarin; each voice has its own", {
        "warn": [("止まれ。所属は？", "Stop. Who are you with?", "firm"), ("멈춰. 소속이 어디야?", "Stop. Who are you with?", "firm"), ("站住！你是哪边的？", "Halt! Which side are you on?", "firm")],
        "spot": [("敵発見！", "Enemy sighted!", "shouting"), ("적 발견!", "Enemy sighted!", "shouting"), ("发现敌人！", "Enemy sighted!", "shouting")],
        "fire": [("撃て！", "Fire!", "shouting"), ("사격 개시!", "Open fire!", "shouting"), ("开火！", "Open fire!", "shouting")],
        "reload": [("リロード！", "Reloading!", "shouting"), ("재장전!", "Reloading!", "shouting"), ("换弹，掩护我！", "Reloading, cover me!", "shouting")],
        "grenade": [("手榴弾だ！伏せろ！", "Grenade! Get down!", "shouting"), ("수류탄! 피해!", "Grenade! Get clear!", "shouting"), ("手雷！快躲开！", "Grenade! Get clear!", "shouting")],
        "flank": [("左から回り込む。", "Going around on the left.", "tense"), ("내가 옆으로 돌아간다.", "I'm going around the side.", "tense"), ("我从侧面过去。", "I'm going in from the side.", "tense")],
        "hurt": [("撃たれた！", "I'm hit!", "in pain"), ("맞았어!", "I'm hit!", "in pain"), ("我中弹了！", "I'm hit!", "in pain")],
        "down": [("一人やられた！", "They got one of us!", "shouting"), ("한 명 당했다!", "One of us is down!", "shouting"), ("有人倒下了！", "Man down!", "shouting")],
        "kill": [("一人排除。", "One eliminated.", "calm"), ("처리했다.", "Dealt with.", "calm"), ("解决了。", "Taken care of.", "calm")],
        "lost": [("見失った。警戒しろ。", "Lost him. Stay alert.", "tense"), ("놓쳤다. 찾아.", "Lost him. Find him.", "tense"), ("人呢？找出来。", "Where is he? Find him.", "tense")],
        "idle": [("海が恋しいな。", "I miss the sea.", "tired"), ("라면 생각난다.", "I could go for ramen.", "tired"), ("这地方真冷。", "This place is freezing.", "tired")],
        "retreat": [("下がれ！", "Fall back!", "shouting"), ("후퇴!", "Retreat!", "shouting"), ("撤退！快！", "Retreat! Quick!", "shouting")]}),
    "strays": ("Strays", "invented Slavic dialect", {
        "warn": [("Stuj tamo! Bližje ne hodaj!", "Stay there! Don't come closer!", "nervous"), ("Naše mesto. Ber se preč!", "Our place. Get lost!", "angry")],
        "spot": [("Vidu ho! Tamo, tamo!", "I see him! There, there!", "shouting"), ("Čužak! Čužak je tu!", "A stranger! There's a stranger!", "shouting")],
        "fire": [("Bij ho! Bij!", "Get him! Get him!", "shouting"), ("Strilaj, durnju, strilaj!", "Shoot, you fool, shoot!", "shouting")],
        "reload": [("Prazna! Čekaj, čekaj!", "Empty! Wait, wait!", "panicked"), ("Kde su patrone?", "Where are the bullets?", "panicked")],
        "grenade": [("Bomba! Bižaj!", "Bomb! Run!", "panicked"), ("Dolu! Dolu!", "Down! Down!", "panicked")],
        "flank": [("Idu okolo!", "I'm going around!", "nervous"), ("Ty zliva, ja zprava!", "You left, me right!", "nervous")],
        "hurt": [("Aah! Moja noha!", "Aah! My leg!", "in pain"), ("Krv... to je moja krv!", "Blood... that's my blood!", "panicked")],
        "down": [("Zabili Miška!", "They killed Mishko!", "shouting"), ("Vstavaj, brate! Vstavaj!", "Get up, brother! Get up!", "crying")],
        "kill": [("Leži! Čižmy su moje!", "He's down! The boots are mine!", "excited"), ("Hotov je. Ber vse!", "He's done. Take everything!", "excited")],
        "lost": [("Kde je? Kde šel?", "Where is he? Where did he go?", "nervous"), ("Ticho... slyšu ho.", "Quiet... I hear him.", "whispers")],
        "idle": [("Zima mi je. A hladen som.", "I'm cold. And I'm hungry.", "tired"), ("Maš cigaretu? Nemaš. Nikto nema.", "Got a cigarette? No. Nobody does.", "sighs")],
        "retreat": [("Preč! Preč odtudy!", "Away! Away from here!", "panicked"), ("Ja ne umru za konzervu!", "I won't die for a can of food!", "panicked")]}),
    "wardens": ("Wardens", "Czech", {
        "warn": [("Stát! Tohle je uzavřená zóna.", "Halt! This is a closed zone.", "firm"), ("Otoč se a jdi. Hned.", "Turn around and leave. Now.", "firm")],
        "spot": [("Kontakt! Narušitel!", "Contact! Intruder!", "shouting"), ("Vidím ho, před námi!", "I see him, in front of us!", "shouting")],
        "fire": [("Palte!", "Fire!", "shouting"), ("Zahajuji palbu!", "Opening fire!", "shouting")],
        "reload": [("Přebíjím!", "Reloading!", "shouting"), ("Měním zásobník, kryj mě!", "Changing magazine, cover me!", "shouting")],
        "grenade": [("Granát!", "Grenade!", "shouting"), ("K zemi!", "Get down!", "shouting")],
        "flank": [("Obcházím ho zprava.", "Going around him on the right.", "tense"), ("Držte pozici, jdu bokem.", "Hold position, I'm going around.", "tense")],
        "hurt": [("Dostal jsem to!", "I'm hit!", "in pain"), ("Jsem zraněný, držím pozici.", "I'm wounded, holding position.", "in pain")],
        "down": [("Máme ztráty!", "We have losses!", "shouting"), ("Padl! Držte linii!", "He's down! Hold the line!", "angry")],
        "kill": [("Narušitel zneškodněn.", "Intruder dealt with.", "calm"), ("Cíl je na zemi.", "Target is down.", "calm")],
        "lost": [("Ztratil jsem ho. Prohledat okolí.", "Lost him. Search the area.", "tense"), ("Kam zmizel?", "Where did he vanish to?", "tense")],
        "idle": [("Žádné rozkazy. Už zase.", "No orders. Again.", "bored"), ("Kdo nás vlastně ještě platí?", "Who's even still paying us?", "tired")],
        "retreat": [("Stáhnout se!", "Pull back!", "shouting"), ("Zpátky na stanoviště!", "Back to the post!", "shouting")]}),
    "crows": ("Carrion Company (Crows)", "Afrikaans", {
        "warn": [("Staan stil, maat. Ons was eerste hier.", "Stand still, friend. We were here first.", "mocking"), ("Loop om. Dis ons s'n.", "Walk around. This is ours.", "firm")],
        "spot": [("Daar's hy!", "There he is!", "shouting"), ("Vars vleis, reg voor!", "Fresh meat, straight ahead!", "excited")],
        "fire": [("Skiet hom!", "Shoot him!", "shouting"), ("Maak hom klaar!", "Finish him!", "shouting")],
        "reload": [("Ek herlaai!", "I'm reloading!", "shouting"), ("Leeg! Dek my!", "Empty! Cover me!", "shouting")],
        "grenade": [("Granaat! Hardloop!", "Grenade! Run!", "shouting"), ("Pasop, granaat!", "Watch out, grenade!", "shouting")],
        "flank": [("Ek gaan om die kant.", "I'm going around the side.", "tense"), ("Hou hom besig, ek kom van agter.", "Keep him busy, I'm coming from behind.", "tense")],
        "hurt": [("Ek's geskiet!", "I'm shot!", "in pain"), ("Eina! Jy gaan betaal daarvoor!", "Ow! You'll pay for that!", "angry")],
        "down": [("Hulle het een van ons!", "They got one of us!", "shouting"), ("Meer buit vir ons.", "More loot for us.", "mocking")],
        "kill": [("Vat alles.", "Take everything.", "calm"), ("Die kraaie eet vandag.", "The crows eat today.", "laughs")],
        "lost": [("Waar's hy heen?", "Where'd he go?", "tense"), ("Hy's naby. Soek hom.", "He's close. Find him.", "tense")],
        "idle": [("Alles hier is te koop.", "Everything here is for sale.", "bored"), ("Nog een kis, dan gaan ons.", "One more crate, then we go.", "tired")],
        "retreat": [("Los dit! Ons gaan!", "Leave it! We're going!", "shouting"), ("Terug! Terug!", "Back! Back!", "shouting")]})}

# bosses and their people speak English, so that a threat is understood
BOSSES = {
    "foreman": ("The Foreman", "Factory. Ran the shift until the end and never clocked out.", {
        "spot": [("You're late for your shift.", "", "menacing")], "fight": [("Back to work!", "", "shouting"), ("I'll put you through the press!", "", "angry")],
        "power": [("Lights out. Everybody goes home in the dark.", "", "menacing")], "dark": [("I know every bolt in this place. Do you?", "", "whispers"), ("I can hear you breathing.", "", "whispers")],
        "swing": [("Hold still!", "", "grunting")], "hurt": [("I've had worse from the machines.", "", "in pain")], "guard dies": [("Good men are hard to replace.", "", "angry")],
        "kill": [("You're fired.", "", "calm")], "idle": [("Quota's not going to fill itself.", "", "muttering")], "death": [("The line... keep the line running...", "", "weak voice")]}),
    "foreman_guards": ("The Foreman's guards", "Factory. Two old shift hands who still take orders.", {
        "spot": [("Boss! Somebody's on the floor!", "", "shouting")], "fight": [("No visitors!", "", "shouting"), ("Keep him off the boss!", "", "shouting")], "reload": [("Loading!", "", "shouting")],
        "hurt": [("I'm bleeding here!", "", "in pain")], "boss dies": [("Boss? Boss!", "", "panicked")], "idle": [("Did you hear something in the pipes?", "", "nervous")]}),
    "jack": ("Jack Marlowe", "Harbor. The eldest, with the machine gun. Loud, enjoys it.", {
        "spot": [("Oi! Private dock, this!", "", "shouting")], "fight": [("Come on then! I've got all day and a big box!", "", "shouting"), ("Keep your head down, sunshine!", "", "mocking")],
        "reload": [("Dean! I'm out, cover!", "", "shouting")], "hurt": [("That all you got?", "", "in pain")], "Ruth dies": [("Ruthie! No... I'll tear you apart!", "", "furious")],
        "Dean dies": [("That was my little brother!", "", "furious")], "kill": [("Chuck him in the canal.", "", "calm")], "death": [("Sorry, kids...", "", "weak voice")]}),
    "ruth": ("Ruth Marlowe", "Harbor. The middle one, with the shotgun. Runs the family.", {
        "spot": [("We've got a rat on the pier.", "", "cold")], "fight": [("Come closer, love. I don't bite.", "", "mocking"), ("Jack, pin him! He's mine!", "", "shouting")],
        "reload": [("Two seconds, darling.", "", "tense")], "hurt": [("You'll pay for that coat.", "", "in pain")], "Jack dies": [("Jack! Right. No more games.", "", "furious")],
        "Dean dies": [("Dean? Dean! You're dead, you hear me?", "", "furious")], "kill": [("Check his pockets.", "", "cold")], "death": [("Don't... touch my boat...", "", "weak voice")]}),
    "dean": ("Dean Marlowe", "Harbor. The youngest, with the rifle. Quiet, precise.", {
        "spot": [("Got one. Two hundred, by the crane.", "", "calm")], "fight": [("Stop moving.", "", "calm"), ("He's behind the container.", "", "calm")], "reload": [("Changing.", "", "calm")],
        "hurt": [("I'm hit. I'm fine.", "", "in pain")], "Jack dies": [("Jack's gone. Jack's gone!", "", "crying")], "Ruth dies": [("You shouldn't have done that.", "", "furious")],
        "kill": [("Done.", "", "calm")], "death": [("It's cold...", "", "weak voice")]}),
    "varga": ("Colonel Varga", "Dam. Commands the Wardens. His men use the Wardens' Czech lines.", {
        "spot": [("Unauthorized person on my dam.", "", "cold")], "fight": [("Marksmen, take him.", "", "commanding"), ("Second squad, left stairs. Go!", "", "commanding")],
        "calls help": [("All posts, this is Varga. Send me everyone.", "", "commanding")], "hurt": [("A scratch. Continue.", "", "in pain")], "man dies": [("He held his post. Will you?", "", "cold")],
        "nobody left": [("Then I will do it myself.", "", "cold")], "kill": [("Bury him outside the wall.", "", "calm")],
        "idle": [("Nobody relieved us. So we remain.", "", "tired"), ("This dam will stand longer than any government.", "", "calm")], "death": [("I was never... relieved...", "", "weak voice")]}),
    "sexton": ("The Sexton", "Old Town. Buries everyone the Widow shoots. Slow, gentle, with a shovel.", {
        "bell": [("That's the bell. Somebody needs a hole.", "", "calm")], "spot": [("There you are. I dug it to your size.", "", "gentle")], "fight": [("Lie down. It's easier.", "", "gentle"), ("Down you go!", "", "shouting")],
        "tunnel": [("Coming up under you.", "", "whispers")], "hurt": [("Mind the coat, I'm working.", "", "in pain")], "Widow dies": [("No. Not her. Not her!", "", "crying"), ("I'll bury this whole town!", "", "furious")],
        "kill": [("Rest now.", "", "gentle")], "death": [("Next to her... please...", "", "weak voice")]}),
    "widow": ("The Widow", "Old Town. Shoots from the church tower. Speaks over a loudspeaker.", {
        "spot": [("I see you, little one.", "", "cold")], "fight": [("Run. I like it when they run.", "", "mocking"), ("That wall is thinner than you think.", "", "cold")], "miss": [("The wind favors you. Once.", "", "cold")],
        "found": [("You climbed all this way to die?", "", "cold")], "hurt": [("You dare?", "", "angry")], "Sexton dies": [("My love? Answer me. Answer me!", "", "crying"), ("Now I have nothing left to be careful for.", "", "furious")],
        "kill": [("One more for the garden.", "", "calm")], "death": [("Ring it... for me...", "", "weak voice")]}),
    "powderman": ("Powderman", "Quarry. A blaster alone too long with his explosives. Cheerful.", {
        "spot": [("Company! Oh, watch your step!", "", "excited")], "fight": [("Fire in the hole!", "", "shouting"), ("Catch!", "", "laughs"), ("Three, two... ah, who's counting!", "", "excited")],
        "trap set off": [("Ha! That one was my favorite!", "", "laughs")], "trap found": [("Hey! I worked hard on that!", "", "angry")], "hurt": [("Careful! I'm full of dynamite!", "", "in pain")],
        "low health": [("If I go, the whole hill goes!", "", "laughs harder")], "kill": [("Now that's a clean blast.", "", "happy")], "idle": [("Red wire, blue wire, who cares wire.", "", "singing"), ("Quiet. I hate quiet.", "", "muttering")],
        "death": [("Should've used... more powder...", "", "weak voice")]}),
    "conductor": ("The Conductor", "Metro. Stalks the dark tunnels. Never raises the voice.", {
        "near": [("Tickets, please.", "", "whispers"), ("This train is out of service.", "", "whispers")], "spot": [("You have no ticket.", "", "calm")], "fight": [("Mind the gap.", "", "calm"), ("End of the line.", "", "calm")],
        "light": [("Turn that light off.", "", "cold")], "hidden": [("Next stop... behind you.", "", "whispers")], "hurt": [("There will be a delay.", "", "in pain")],
        "kill": [("Your journey ends here.", "", "calm")], "death": [("All... change...", "", "weak voice")]})}

# role: who it is, group or boss whose lines it says, voices to choose from. Kuroshio's voices say one line of each kind, the others all of them.
ROLES = {
    "longstone_1": ("American", "longstone", ["qQ6yw8h6WDUGtFoZPHRq", "GLSWsaquVBsIPLPPRi2s", "YRJMFMoNhLEYl3Nae0G6"]),
    "longstone_2": ("British", "longstone", ["2EBnrRne4qUmwi2XwSnN", "XPItcki6tTIlq8JhllXm", "0tVK0eY5tzpj132PPkMX", "6WwXjDDEMyNmFG95zycZ"]),
    "rubezh_1": ("First voice", "rubezh", ["d1YGmoZ35cLrWzsQ4MUR", "Md2pr26aPP0ssVmChwx5", "LlfRWlOnd3NaQBSoUtnl"]),
    "rubezh_2": ("Second voice", "rubezh", ["Ep3Y4SsCIRz1gD3edazw", "DVso8k6q6ej2US2Ix1Qp", "egL9qpnygJQprEfLRzjv"]),
    "kuroshio_1": ("Japanese", "kuroshio", ["WS5V1vTIpnh4YmfszI30", "KrlCV12N7RTic1vsEYJx", "mEkNcstZ8i4YZXsny0iJ"]),
    "kuroshio_2": ("Korean", "kuroshio", ["exZY3I24bPRPkvuZxg5g", "WnFTM7Gw75NWybKycaRt", "gIVIvVX8u8uNgpTFgJSR"]),
    "kuroshio_3": ("Mandarin", "kuroshio", ["vBK1ICucZ4f5G7wjYUBd", "GDkU3UKnKwSDuqAcBGgF", "o22kMsJiTnoh4MMiZemc"]),
    "strays_1": ("First voice", "strays", ["4WjqQTtZXTzFvVK1Leq6", "YFuubNpqt7R79QfFQslw", "TARkqQ4T7Wpf7iCSArKG"]),
    "strays_2": ("Second voice", "strays", ["Jz0tYizseI7Df4mfO9FY", "ORj2QX1ZOw3xbwFO9F41", "jJ1MUnCKtrOI23TlUUHc"]),
    "wardens_1": ("First voice", "wardens", ["9MOV4DdePffpM2yTnNzR", "QQEKqkfC43uPPOnuPhjI", "D1LNCOQHlCHhPZmK7fsn"]),
    "wardens_2": ("Second voice", "wardens", ["8XVMOvnpjgAsRpgczIpg", "3Pb4nTupMRjHRX2xa2di", "TAjlf9e3ouUpUzT9VyIy"]),
    "crows_1": ("First voice", "crows", ["oCiGCF0Ba08sC5DE7Cfe", "Nw7fOqX1SwUzpCRXzSBE", "Ua6EOz37AESFX3Pwk2Qy"]),
    "crows_2": ("Second voice", "crows", ["Ua6EOz37AESFX3Pwk2Qy", "Nw7fOqX1SwUzpCRXzSBE", "oCiGCF0Ba08sC5DE7Cfe"]),
    "foreman": ("", "foreman", ["YRJMFMoNhLEYl3Nae0G6", "C6J5avpvCt5D3XfSKeaC", "RsWhJadjwfxA0DsrtYJe", "1aPDmPEYltTp3yDMQLiT"]),
    "foreman_guards": ("", "foreman_guards", ["YmVg4ttFt2KSPXVlxpRw", "sb6hIJZu1Cu9UKHIMUdc", "3mITfRoOBESZH8BenTrM"]),
    "jack": ("", "jack", ["sQGQZsvZ9uPuxtTy1uNh", "6VgigPFWF0sNZy1BthVg", "KHRvDizAHFVPzoSehNY6"]),
    "ruth": ("", "ruth", ["Zcmn5ok6KSaf2Tikziif", "YC9NjC58jpXEqLpIxUeA", "ejl43bbp2vjkAFGSmAMa"]),
    "dean": ("", "dean", ["Lu3VYEyS9j8TTjpw2Ow5", "ZPscCHzkUPfwf2Lb8iTN", "6WwXjDDEMyNmFG95zycZ"]),
    "varga": ("", "varga", ["WzVKtqQpTUUQ2JNx8YxI", "XaEUesE01wKIKaa0xI0h", "M9PBBTZ5jyknwzAesEA3"]),
    "sexton": ("", "sexton", ["Av4Fi2idMFuA8kTbVZgv", "KHRvDizAHFVPzoSehNY6", "2EBnrRne4qUmwi2XwSnN"]),
    "widow": ("", "widow", ["rl5Q2u6U81iTG1BKztyX", "Qbw4VpyUrHEG7NigKzty", "Zcmn5ok6KSaf2Tikziif"]),
    "powderman": ("", "powderman", ["OTMqA7lryJHXgAnPIQYt", "3mITfRoOBESZH8BenTrM", "Av4Fi2idMFuA8kTbVZgv"]),
    "conductor": ("", "conductor", ["M9PBBTZ5jyknwzAesEA3", "AocjYzHzWRalprWmBG9m", "80POrI92mU3QZbdwHl4r", "kIGjGXPDMVeeNzyvQ4hG"])}


def lines(role):
    """What this role says: (event, number, text, meaning, delivery)."""
    says = ROLES[role][1]
    script = (GROUPS.get(says) or BOSSES[says])[2]
    only = int(role[-1]) if says == "kuroshio" else None
    return [(event, i, *line) for event, all in script.items() for i, line in enumerate(all, 1) if only in (None, i)]


def prompt(text, delivery):
    return f"[{delivery}] {text}"


if __name__ == "__main__":
    total = sum(len(lines(r)) for r in ROLES)
    print(f"{len(ROLES)} voices, {total} clips, {sum(len(prompt(l[2], l[4])) for r in ROLES for l in lines(r))} characters with delivery tags, for one take each")
    for r in ROLES:
        print(f"  {r}: {len(lines(r))}")
