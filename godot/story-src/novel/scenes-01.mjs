// The opening: Suho's last night in Seoul (a prologue on its own set) and
// chapter 1, waking up as Lloyd Frontera, in the order of 001.txt. Lines with
// bg 'seoul' play over the Seoul room (scripts/story/prologue_set.gd); `shot`
// picks its camera and `phone` fills the phone screen. Our own words; see
// facts.md for what the chapter establishes.
const S = (s, t, shot, extra = {}) => ({s, t, bg: 'seoul', shot, ...extra})
const opening = [
  'Chapter 1',
  'In the cold north of Lorasia lay the barony of Frontera: poor, remote, and about to lose everything.',
  'A swindler had taken the baron’s fortune. The seizure notices went up at the end of winter. Within a year, the baron and his lady were gone.',
  'Their son Lloyd, the estate’s notorious drunk, outlived them by five months, and died in his usual room above the tavern.',
  'The knight who had guarded him, Javier Asrahan, buried him alone, and set out on the road that would make him a legend.',
].join('\n\n')

export default {
  seoul: {
    title: 'Knight of Blood and Iron',
    intro: [
      S('Narrator', 'Seoul, in the small hours. A boarding-house room of two pyeong: about the size of a parking space, with wallpaper the colour of old tea.', 'room'),
      S('Narrator', 'This is Kim Suho, civil engineering student. Lectures by day. Part-time jobs by night. Sleep, when there is any left over.', 'room'),
      S('Suho (thought)', 'Assignments, finished. All of them. Which means tomorrow I get thirty extra minutes in bed. Thirty. I could cry.', 'desk', {mood: 'tired'}),
      S('Narrator', 'Beside the textbooks, a box of tissues. Exhaustion gives him nosebleeds the way other people get hiccups.', 'desk'),
      S('Narrator', 'By the door, a red seizure sticker. He peeled it off the front door of his parents’ house years ago, and has never managed to throw it away.', 'door'),
      S('Suho (thought)', 'I was doing my military service when the real estate scam hit them. The house went. The savings went. Then they went, and left the debt behind.', 'door', {mood: 'sad'}),
      S('Suho (thought)', 'I renounced the inheritance so the debt would end with them. Since then: scholarships, shifts, and the boarding house’s free rice and kimchi.', 'window'),
      S('Narrator', 'He is not complaining. Complaining costs energy, and energy costs money.', 'window'),
      S('Narrator', 'Tonight, to relax, he picks up his phone and opens a fantasy novel. That turns out to be a mistake.', 'bed', {fx: 'ui_move'}),
    ],
    outro: [
      S('Narrator', 'Knight of Blood and Iron: the epic of Javier Asrahan, a cold, brilliant knight who rises to become the greatest swordsman on the continent.', 'phone',
        {phone: {title: 'Knight of Blood and Iron', text: opening}}),
      S('Suho (thought)', 'A swindler. A family that loses everything. Parents who can’t carry the debt.', 'phone', {mood: 'sad'}),
      S('Suho (thought)', 'And a son who does nothing but drink until it kills him. Nobody even tried to fix it.', 'phone'),
      S('Suho (thought)', 'You don’t pay off a debt with tears. You pay it off with work. They had land. A whole estate! You could build anything on it.', 'window'),
      S('Narrator', 'He reads on, chapter after chapter, while the rain moves across the city and the window slowly turns grey.', 'window'),
      S('Narrator', 'At the end of the first volume he opens the comments, which he has never done in his life.', 'phone',
        {phone: {comments: [['readerKim', 'the frontera arc hurts every time'], ['nightshift_cat', 'lloyd frontera, the wastrel. the man was a natural disaster']]},
         choices: [
           {id: 'trash', text: '“Lloyd Frontera is the worst wastrel in fiction.”'},
           {id: 'fix', text: '“Give me that estate and I’d have it out of debt.”'},
           {id: 'javier', text: '“Javier stayed loyal to that family to the end. Respect.”'},
         ]}),
    ],
    react: {
      trash: [
        S('Narrator', 'He posts it. Four hundred strangers agree within a minute. It is the most popular he has ever been.', 'phone',
          {phone: {comments: [['suho_engineer', 'Lloyd Frontera is the worst wastrel in fiction.'], ['readerKim', 'agreed lol'], ['nightshift_cat', 'say it louder']]}}),
      ],
      fix: [
        S('Narrator', 'He posts it. Somebody replies at once: “then go and do it, engineer.” He laughs at the screen, alone, at five in the morning.', 'phone',
          {phone: {comments: [['suho_engineer', 'Give me that estate and I’d have it out of debt. Heating, roads, drainage. It’s not even hard.'], ['readerKim', 'then go and do it, engineer']]}}),
      ],
      javier: [
        S('Narrator', 'He posts it. Nobody replies. Everyone else in the comments is asleep, like sensible people.', 'phone',
          {phone: {comments: [['suho_engineer', 'Javier stayed loyal to that family to the end. Respect.'], ['nightshift_cat', 'he deserved a better employer tbh']]}}),
      ],
    },
    after: [
      S('Narrator', 'The phone slides onto his face. He falls asleep with the first light coming in, exactly the way he always does.', 'dark'),
      {s: 'Narrator', t: 'He will not wake up here.', bg: 'black'},
    ],
    check: 'The comment and the red sticker are staging; the chapter only says he stayed up reading after finishing his assignments.'
  },

  road: {
    intro: [
      {s: 'System', t: '[The RP (Relationship Point) System has been activated.]', bg: 'black', fx: 'system',
        sys: {kind: 'notice', title: '[RP System activated]', body: 'Earn RP by improving your relationships with key characters.\nInvest RP to unlock talent skills.', rows: [['Current RP', '0']]}},
      {s: 'Suho (thought)', t: '…RP? Unlock what? Sleepy. Thirty extra minutes. I earned them.', bg: 'black', mood: 'tired'},
      {s: 'Javier', t: 'Please wake up.', bg: 'black'},
      {s: 'Javier', t: 'It is late, Lord Lloyd. It is time to get up.', bg: 'black'},
      {s: 'Suho (thought)', t: '“Lord Lloyd”? My room is two pyeong and the door is locked. Who is talking to me?', bg: 'black', mood: 'shock'},
      {s: 'Javier', t: 'You’re awake. Rather quickly, for once.', mood: 'deadpan'},
      {s: 'Lloyd (thought)', t: 'Silver hair. Ice for a face. Smiles with one corner of his mouth. That’s the illustration from the book. That’s…', mood: 'shock'},
      {s: 'Lloyd', t: 'Javier… Asrahan?'},
      {s: 'Javier', t: 'You remember my name at last. I’m grateful.', mood: 'deadpan'},
      {s: 'Lloyd (thought)', t: 'He does not look grateful. He looks like a man who was told to babysit a bear.'},
      {s: 'Javier', t: 'The baron has entrusted me with your protection. So that there is no repeat of last night.'},
      {s: 'Javier', t: 'Three tables. Five chairs. Nineteen plates. Six candlesticks. And the tavern keeper’s prized buffalo horn.'},
      {s: 'Lloyd (thought)', t: 'I was reading a book in my room. I am innocent. My head, unfortunately, has a hangover that disagrees.', mood: 'tired'},
      {s: 'Lloyd', t: 'Could I at least have some water?'},
      {s: 'Narrator', t: 'The room is large, clean and expensive. Every piece of furniture in it wears the same small red slip of paper.'},
    ],
    intro_scene: 'talk',
    intro_with: 'javier',
    plan: [
      ['stake', 'Read the red notices', [[-18.4, 4.4], [-10.3, -0.4], [-12.0, -3.3]], 3],
      ['stake', 'Look in the mirror', [[-15.4, -3.2]]],
    ],
    floor: 9.6,
    work: [
      [
        {s: 'Javier', t: 'Have you forgotten? They are seizure notices. They went up yesterday.'},
        {s: 'Lloyd (thought)', t: 'The opening of the book. A swindler, the barony seized, the baron and his wife gone within the year. And their son drinks himself to death five months later.', mood: 'shock'},
        {s: 'Lloyd (thought)', t: 'I didn’t move into a noble family. I moved into the first casualty of the prologue.'},
      ],
      [
        {s: 'Narrator', t: 'A few hours later. The mirror has a red slip on it too.'},
        {s: 'Lloyd (thought)', t: 'Sleek black hair. A face that has never once been worried about rent. So this is Lloyd Frontera. So this is me.', mood: 'shock'},
        {s: 'Lloyd (thought)', t: 'And yet… a baron’s son in a backwater. No rebellions, no court intrigue. A quiet niche market. I could like this. If I clear the debt.'},
      ],
    ],
    outro: [
      {s: 'Lloyd (thought)', t: 'One year until the baron and baroness give up. Two years until the debt is due. And I arrived the day after the notices went up. Thanks, author.'},
      {s: 'Lloyd', t: 'Javier. Does our estate have a lot of money?'},
      {s: 'Javier', t: 'I beg your pardon?'},
      {s: 'Lloyd', t: 'If we asked the residents to chip in, how much could we raise? Not taxes. More like… a fundraising campaign.'},
      {s: 'Javier', t: 'For what purpose?', mood: 'deadpan'},
      {s: 'Lloyd', t: 'Forget it.'},
      {s: 'Lloyd (thought)', t: 'Asking people who are terrified of me for money, without a reason. Brilliant. That would end in pitchforks.'},
      {s: 'Lloyd (thought)', t: 'It’s my family all over again. A scam, a debt, a seizure. I am not going through that twice.', mood: 'sad'},
      {s: 'Lloyd', t: 'I need a walk.'},
    ],
    outro_with: 'javier',
    check: 'Checked against 001.txt.'
  },

  hall: {
    outro: [
      {s: 'Lloyd (thought)', t: 'A dignified woman, ageing beautifully. The only person in this house with that air. Marbella Frontera. Lloyd’s mother.', mood: 'shock'},
      {s: 'Lloyd (thought)', t: 'What mother doesn’t recognise her own son? If she notices, I’m finished.'},
      {s: 'Baroness', t: 'Are you going out to drink again?', mood: 'sad'},
      {s: 'Baroness', t: 'Try not to overdo it. It isn’t good for your health.'},
      {s: 'Narrator', t: 'She sighs, and walks on. She has not noticed. She has simply stopped expecting anything else.'},
      {s: 'Lloyd (thought)', t: 'When I came home hungover as a freshman, Mom would make me dried pollack soup without a word. Those days aren’t coming back.', mood: 'sad'},
      {s: 'Lloyd (thought)', t: 'These ones might. If I don’t waste them.'},
    ],
    outro_with: 'baroness',
    check: 'Checked against 001.txt. The walk to the tavern, the residents’ fear and the ondol idea open chapter 2’s quest.'
  },
}
