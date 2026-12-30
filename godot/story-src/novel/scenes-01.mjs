// The opening: Suho's last night in Seoul (a prologue played on its own set)
// and chapter 1, waking up as Lloyd Frontera. Lines with bg 'seoul' play over
// the Seoul room (scripts/story/prologue_set.gd); `shot` picks its camera and
// `phone` fills the phone screen.
const S = (s, t, shot, extra = {}) => ({s, t, bg: 'seoul', shot, ...extra})
const ending = [
  'Winter took the north early that year. The creditors took House Frontera a little earlier.',
  'The baron and the baroness died in a rented room in the capital, owing money to the man who rented it to them.',
  'Of their son, Lloyd, the chronicle records only that he was a disgrace, and that nobody came to his grave.',
  'THE END'
].join('\n\n')

export default {
  seoul: {
    title: 'One more chapter',
    intro: [
      S('Narrator', 'Seoul. Twenty to three in the morning. A room the size of a parking space, rented by the month, paid for by the week.', 'room'),
      S('Narrator', 'This is Kim Suho. Civil engineering student, part-time site labourer, and full-time owner of other people’s money.', 'room'),
      S('Suho (thought)', 'Soil mechanics exam in six hours. Rent due in three days. Bank balance… we don’t talk about the bank balance.', 'desk', {mood: 'tired'}),
      S('Narrator', 'His hard hat hangs by the door, still dusty from a twelve-hour shift pouring a basement for a building he will never afford to live in.', 'door'),
      S('Narrator', 'Under it, the landlord has taped a notice. Red paper. Landlords have a feeling for colour.', 'door'),
      S('Suho (thought)', 'Red means urgent. Everything in my life is red. If I bled, they’d send a notice about that too.', 'door'),
      S('Suho (thought)', 'Okay. Focus. Consolidation of saturated clay. Water leaves the soil, the soil settles. Simple.', 'desk'),
      S('Narrator', 'He reads the same paragraph four times. Then his phone buzzes on the bed, and the paragraph loses.', 'bed', {fx: 'ui_move',
        choices: [{id: 'study', text: 'Finish the chapter on clay first'}, {id: 'phone', text: 'Check the phone (one minute)'}]}),
    ],
    react: {
      study: [
        S('Suho (thought)', 'No. Clay first. A grown man can resist a phone for one page.', 'desk'),
        S('Narrator', 'He lasts nine minutes, which his classmates would call a personal record.', 'bed'),
      ],
      phone: [
        S('Suho (thought)', 'One minute. It’s probably just the bank, wishing me a good night.', 'bed'),
      ],
      trash: [
        S('Narrator', 'He posts it. Four hundred strangers agree within a minute. It is the most popular he has ever been.', 'phone',
          {phone: {comments: [['suho_engineer', 'Lloyd Frontera is the worst trash in the history of fiction.'], ['readerKim', 'agreed lol'], ['nightshift_cat', 'say it louder']]}}),
      ],
      fix: [
        S('Narrator', 'He posts it. Somebody replies at once: “Then go and do it, engineer.” He laughs at the screen, alone, at three in the morning.', 'phone',
          {phone: {comments: [['suho_engineer', 'Give me that estate and I’d fix it in a year. Roads, heating, drainage. It’s not even hard.'], ['readerKim', 'then go and do it, engineer']]}}),
      ],
      javier: [
        S('Narrator', 'He posts it. The author, who reads every comment, does not reply. The author is asleep, like a sensible person.', 'phone',
          {phone: {comments: [['suho_engineer', 'Javier deserved a better lord than that drunk.'], ['nightshift_cat', 'javier deserved a better everything']]}}),
      ],
    },
    outro: [
      S('Narrator', 'It is the web novel he has followed for three years. Tonight it ends.', 'phone',
        {phone: {title: 'Final chapter', text: 'Javier Asrahan sheathed his sword for the last time…'}}),
      S('Narrator', 'Its hero is Javier Asrahan: a swordsman with a tragic past, a terrible sleep schedule and impossible cheekbones.', 'phone'),
      S('Narrator', 'Its most hated character is not the villain. It is Lloyd Frontera, only son of a poor northern baron.', 'phone'),
      S('Suho (thought)', 'Drinks. Gambles. Insults everyone. Sells the last of his family’s land to pay a bar tab. Readers call him “the Trash of Frontera”.', 'phone'),
      S('Narrator', 'Suho reads the ending.', 'phone', {phone: {title: 'Final chapter', text: ending}}),
      S('Suho (thought)', '“Nobody came to his grave.” Brutal. Accurate, but brutal.', 'phone', {mood: 'deadpan'}),
      S('Suho (thought)', 'You know what makes me angry? They had land. A river, a mountain, a swamp. You could build anything up there.', 'window'),
      S('Suho (thought)', 'Drain the swamp, heat the floors, cut a road to the mountain… Twenty years of work. And they sold it for drinks.', 'window'),
      S('Narrator', 'He opens the comments. He has never left a comment in his life.', 'phone',
        {phone: {comments: [['readerKim', 'RIP the frontera family, killed by their own son'], ['nightshift_cat', 'author pls give javier a nap']]},
         choices: [
           {id: 'trash', text: '“Lloyd Frontera is the worst trash in fiction.”'},
           {id: 'fix', text: '“Give me that estate and I’d fix it in a year.”'},
           {id: 'javier', text: '“Javier deserved a better lord.”'},
         ]}),
    ],
    after: [
      S('Narrator', 'The phone slides onto his face. He falls asleep in the middle of a sentence about clay.', 'dark'),
      {s: 'Narrator', t: 'Nobody notices. Nobody ever has.', bg: 'black'},
    ],
    check: 'The novel does not explain the transmigration; the comment and the room are the game’s staging. Check Suho’s age, the exam and his part-time job against chapter 1.'
  },

  road: {
    intro: [
      {s: 'Lloyd (thought)', t: '…Head. Hurts. Why does my mouth taste like the floor of a pub?', bg: 'black', mood: 'tired'},
      {s: 'Maid', t: 'Young master! The baron says if you are alive you are to come down at once. If you are dead, also come down at once.', bg: 'black'},
      {s: 'Lloyd (thought)', t: '“Young master”? Since when does my landlord employ a maid?', bg: 'black'},
      {s: 'Lloyd (thought)', t: 'This isn’t my room. My room doesn’t have a ceiling this high. My room barely has a ceiling.', mood: 'shock'},
      {s: 'Lloyd (thought)', t: 'Silk sheets. A wardrobe full of coats. An empty bottle that smells more expensive than my tuition. And these hands…', mood: 'shock'},
      {s: 'Lloyd (thought)', t: 'Soft. No calluses. No scar from the rebar. Whose hands are these?'},
      {s: 'Narrator', t: 'There is a mirror across the room. It has been waiting a long time to be useful.'},
    ],
    plan: [
      ['stake', 'Look in the mirror', [[-15.4, -3.2]]],
      ['stake', 'Read the red notices', [[-18.4, 4.4], [-10.3, -0.4], [-12.0, -3.3]], 3],
    ],
    floor: 9.6,
    work: [
      [
        {s: 'Lloyd (thought)', t: 'Blond. Handsome. The face of a man who has never once paid for anything.', mood: 'shock'},
        {s: 'Lloyd (thought)', t: 'I know this face. The illustration from chapter twelve. “The Trash of Frontera.” No. No, no, no.'},
      ],
      [
        {s: 'Lloyd (thought)', t: '“Seized by order of the creditors of House Frontera.” On the wardrobe. On the desk. On a painting that isn’t there any more.'},
        {s: 'Lloyd (thought)', t: 'I read this scene. The ruin. The parents dying in a rented room. I’m not the reader any more. I’m the debt.'},
      ],
    ],
    outro: [
      {s: 'System', t: 'Ding.', fx: 'unlock'},
      {s: 'System', t: '[Welcome, Lloyd Frontera.]', sys: {kind: 'notice', title: '[Welcome]', body: 'Host confirmed: Lloyd Frontera.\nThe System is now active.'}},
      {s: 'Lloyd (thought)', t: 'A status window. Floating. In my bedroom. Either this is real, or I died and the afterlife is a mobile game.'},
      {s: 'System', t: '[A new quest has been issued.]', sys: {kind: 'quest', title: '[Quest] Save House Frontera',
        body: 'Prevent the ruin of the Frontera family.', reward: 'Relationship Points (RP), the Skill Shop', penalty: 'The original ending', time: 'Before the seizure'}},
      {s: 'Lloyd (thought)', t: 'Penalty: “the original ending”. I know the original ending. Nobody came to my grave.', mood: 'shock'},
      {s: 'Lloyd (thought)', t: 'Hello? Settings? Log out? Is there a customer service number?'},
      {s: 'System', t: '[Request denied.]', fx: 'system_denied'},
      {s: 'Narrator', t: 'Someone knocks on the door like a man who has been sent to knock and resents it.'},
    ],
    after: [
      {s: 'Narrator', t: 'Downstairs, the household knight is waiting. He was hired to drag Lloyd home from taverns. He is very good at his job and hates it.'},
    ],
    meet: [
      {s: 'Javier', t: 'You’re awake. And standing. The baron will call it a miracle.', mood: 'deadpan'},
      {s: 'Lloyd (thought)', t: 'Black hair, tired eyes, a sword older than me. Javier Asrahan. The hero of the book. In person. Looking at me like I’m something on his boot.'},
      {s: 'Lloyd', t: 'Good morning, Javier. You look well. Have you slept?', mood: 'grin'},
      {s: 'Javier', t: 'You have never asked me that. You have never asked me anything except for money and wine.', mood: 'deadpan'},
      {s: 'Lloyd (thought)', t: 'In the book he never sleeps. Insomnia. Years of it. Remember that. Everything he hates about me, I can fix with time. Time and paperwork.'},
      {s: 'Lloyd', t: 'Then let me start. I know how this story ends.'},
      {s: 'Javier', t: 'Then do try to arrive sober.'},
    ],
    check: 'Check the System’s first words and quest, the maid’s call and how Javier first appears against chapter 1. The mirror and the notices follow the webtoon’s opening as remembered.'
  },
}
