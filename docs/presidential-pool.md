# Presidential quote pool (100)

Every line the app asks anyone to say is one of these 100 quotes by U.S. presidents (owner decision, Dec 8, 2026).
Source of truth: `app/content/phrase_pool.json`, built by `scripts/build_presidential_pool.py` from
`scripts/presidential_candidates.py`; texts were checked word for word against reliable sources by
`scripts/verify_pool_sources.py` (result: `docs/presidential-pool-verification.json`, 110 of 110 candidates matched).

## Ranking

Rank 1 = most widely recognized by the general U.S. public, 100 = least. **This is our estimate, not survey data.**
It is stored as `rank` (1..100, unique) on each entry and shown on cards as "#N of 100 most recognized".

## Assignment

The 1,000 celebrity profiles keep their voices. Each profile is assigned a line weighted toward recognizable ones
(rank 1 about 4x as likely as rank 100), every line is used by at least one profile, and each line is paced to fit
5 to 21 seconds at that profile's speaking rate. The three weekly featured lines are pool quotes.
Create Your Own lets a user pair any celebrity with any quote.

## Copyright basis

Official presidential addresses and remarks are U.S. federal government works (17 U.S.C. 105): no copyright.
Campaign speeches, books, letters and private remarks can be copyrighted or estate-controlled, so none are used.
Seven lines were said before or outside the presidency (Lincoln's House Divided and Lyceum speeches and Cooper Union,
Theodore Roosevelt as vice president in 1901 and in 1910, Harding in 1920 as a senator); they rely on publication before 1931.
Each entry carries a `public_domain_basis` note.

## Left out, and why

- Thomas Jefferson's Danbury Baptists letter ("wall of separation") and Washington's Newport letter: no reliable text source could be matched.
- Theodore Roosevelt "muck-rake": the draft text was not the real wording.
- Lincoln Emancipation Proclamation fragment: low value and unverified.
- Declaration of Independence (not a presidential address), "I Have a Dream" (not a president; estate copyright), Neil Armstrong (not a president).
- "Ich bin ein Berliner" (non-English words), Clinton "I did not have sexual relations" (tone), LBJ "We shall overcome" passage (dated term), Reagan "evil empire" (does not stand alone), "trust but verify" (Russian transliteration).
- Campaign lines: Obama "Yes we can" 2008 and "Change has come", Bush "Read my lips", Trump "Make America Great Again".
- Reagan Challenger address "slipped the surly bonds" (embedded poem), the apocryphal Lincoln "fool all the people", and every nursery rhyme and proverb.
- Verified but less recognized than the top 100 (cut): Carter "more is not better", Ford prayers, Jefferson majority, Wilson champions, Hoover "bright hope", Lincoln to Hodges, Wilson open covenants, Nixon peacemaker, Washington good faith, Adams honest and wise.

## Ranked list

| Rank | President | Year | Work | Quote |
|---:|---|---|---|---|
| 1 | John F. Kennedy | 1961 | Inaugural Address | And so, my fellow Americans: ask not what your country can do for you—ask what you can do for your country. |
| 2 | Abraham Lincoln | 1863 | Gettysburg Address | Four score and seven years ago our fathers brought forth on this continent, a new nation, conceived in Liberty, and dedicated to the proposition that all men are created equal. |
| 3 | Franklin D. Roosevelt | 1933 | First Inaugural Address | So, first of all, let me assert my firm belief that the only thing we have to fear is fear itself—nameless, unreasoning, unjustified terror which paralyzes needed efforts to convert retreat into advance. |
| 4 | Ronald Reagan | 1987 | Remarks at the Brandenburg Gate, Berlin | General Secretary Gorbachev, if you seek peace, if you seek prosperity for the Soviet Union and Eastern Europe, if you seek liberalization: Come here to this gate! Mr. Gorbachev, open this gate! Mr. Gorbachev, tear down this wall! |
| 5 | Franklin D. Roosevelt | 1941 | Address to Congress Requesting a Declaration of War with Japan | Yesterday, December 7, 1941—a date which will live in infamy—the United States of America was suddenly and deliberately attacked by naval and air forces of the Empire of Japan. |
| 6 | John F. Kennedy | 1962 | Address at Rice University on the Nation's Space Effort | We choose to go to the Moon. We choose to go to the Moon in this decade and do the other things, not because they are easy, but because they are hard. |
| 7 | Abraham Lincoln | 1863 | Gettysburg Address | We here highly resolve that these dead shall not have died in vain, that this nation, under God, shall have a new birth of freedom, and that government of the people, by the people, for the people, shall not perish from the earth. |
| 8 | Richard Nixon | 1973 | Question-and-answer session with the Associated Press Managing Editors | People have got to know whether or not their President is a crook. Well, I am not a crook. I have earned everything I have got. |
| 9 | Abraham Lincoln | 1858 | House Divided speech | A house divided against itself cannot stand. I believe this government cannot endure, permanently half slave and half free. |
| 10 | Barack Obama | 2017 | Farewell Address | A creed at the core of every American whose story is not yet written: Yes we can. Yes we did. Yes we can. |
| 11 | Theodore Roosevelt | 1901 | Speech at the Minnesota State Fair | A good many of you are probably acquainted with the old proverb: “Speak softly and carry a big stick—you will go far.” If a man continually blusters, if he lacks civility, a big stick will not save him from trouble. |
| 12 | Gerald Ford | 1974 | Remarks on Taking the Oath of Office | My fellow Americans, our long national nightmare is over. Our Constitution works; our great Republic is a government of laws and not of men. Here the people rule. |
| 13 | George W. Bush | 2001 | Remarks to rescue workers at the World Trade Center site | I can hear you! The rest of the world hears you! And the people who knocked these buildings down will hear all of us soon! |
| 14 | Harry S. Truman | 1953 | Farewell Address | The President—whoever he is—has to decide. He can't pass the buck to anybody. No one else can do the deciding for him. That's his job. |
| 15 | Theodore Roosevelt | 1910 | Citizenship in a Republic (Sorbonne speech) | The credit belongs to the man who is actually in the arena, whose face is marred by dust and sweat and blood; who strives valiantly; who errs, who comes short again and again. |
| 16 | Dwight D. Eisenhower | 1961 | Farewell Address | In the councils of government, we must guard against the acquisition of unwarranted influence, whether sought or unsought, by the military-industrial complex. The potential for the disastrous rise of misplaced power exists and will persist. |
| 17 | Abraham Lincoln | 1865 | Second Inaugural Address | With malice toward none, with charity for all, with firmness in the right, as God gives us to see the right, let us strive on to finish the work we are in, to bind up the nation's wounds. |
| 18 | Bill Clinton | 1996 | State of the Union Address | The era of big Government is over. But we cannot go back to the time when our citizens were left to fend for themselves. |
| 19 | Ronald Reagan | 1981 | First Inaugural Address | In this present crisis, government is not the solution to our problem; government is the problem. From time to time we've been tempted to believe that society has become too complex to be managed by self-rule. |
| 20 | John F. Kennedy | 1961 | Inaugural Address | Let every nation know, whether it wishes us well or ill, that we shall pay any price, bear any burden, meet any hardship, support any friend, oppose any foe to assure the survival and the success of liberty. |
| 21 | George W. Bush | 2001 | Address to a Joint Session of Congress after the September 11 attacks | Either you are with us, or you are with the terrorists. From this day forward, any nation that continues to harbor or support terrorism will be regarded by the United States as a hostile regime. |
| 22 | George W. Bush | 2002 | State of the Union Address | States like these, and their terrorist allies, constitute an axis of evil, arming to threaten the peace of the world. |
| 23 | Woodrow Wilson | 1917 | War Message to Congress | The world must be made safe for democracy. Its peace must be planted upon the tested foundations of political liberty. |
| 24 | George H. W. Bush | 1989 | Inaugural Address | I have spoken of a thousand points of light, of all the community organizations that are spread like stars throughout the Nation, doing good. |
| 25 | John F. Kennedy | 1961 | Inaugural Address | Let the word go forth from this time and place, to friend and foe alike, that the torch has been passed to a new generation of Americans—born in this century, tempered by war, disciplined by a hard and bitter peace, proud of our ancient heritage. |
| 26 | Abraham Lincoln | 1861 | First Inaugural Address | The mystic chords of memory, stretching from every battlefield and patriot grave to every living heart and hearthstone all over this broad land, will yet swell the chorus of the Union, when again touched, as surely they will be, by the better angels of our nature. |
| 27 | Franklin D. Roosevelt | 1940 | Fireside Chat on National Security (“Arsenal of Democracy”) | We must be the great arsenal of democracy. For us this is an emergency as serious as war itself. |
| 28 | Franklin D. Roosevelt | 1941 | State of the Union Address (Four Freedoms) | In the future days, which we seek to make secure, we look forward to a world founded upon four essential human freedoms. The first is freedom of speech and expression—everywhere in the world. |
| 29 | Lyndon B. Johnson | 1968 | Address to the Nation on Vietnam and his decision not to seek reelection | I shall not seek, and I will not accept, the nomination of my party for another term as your President. |
| 30 | Barack Obama | 2011 | Remarks on the death of Osama bin Laden | Tonight, I can report to the American people and to the world that the United States has conducted an operation that killed Osama bin Laden, the leader of al Qaeda. |
| 31 | Ronald Reagan | 1986 | Address to the Nation on the Challenger disaster | The future doesn't belong to the fainthearted; it belongs to the brave. The Challenger crew was pulling us into the future, and we'll continue to follow them. |
| 32 | Abraham Lincoln | 1863 | Gettysburg Address | The world will little note, nor long remember what we say here, but it can never forget what they did here. |
| 33 | John F. Kennedy | 1961 | Inaugural Address | Let us begin anew—remembering on both sides that civility is not a sign of weakness, and sincerity is always subject to proof. Let us never negotiate out of fear. But let us never fear to negotiate. |
| 34 | Richard Nixon | 1969 | Address to the Nation on the War in Vietnam | And so tonight—to you, the great silent majority of my fellow Americans—I ask for your support. |
| 35 | George H. W. Bush | 1990 | Remarks on the Iraqi invasion of Kuwait | This will not stand. This will not stand, this aggression against Kuwait. |
| 36 | Thomas Jefferson | 1801 | First Inaugural Address | Every difference of opinion is not a difference of principle. We have called by different names brethren of the same principle. We are all Republicans, we are all Federalists. |
| 37 | George W. Bush | 2006 | Remarks on the nomination of Rob Portman, with questions from reporters | I hear the voices, and I read the front page, and I know the speculation. But I'm the decider, and I decide what is best. |
| 38 | John F. Kennedy | 1963 | Commencement Address at American University | For, in the final analysis, our most basic common link is that we all inhabit this small planet. We all breathe the same air. We all cherish our children's future. And we are all mortal. |
| 39 | Abraham Lincoln | 1862 | Annual Message to Congress | The dogmas of the quiet past are inadequate to the stormy present. The occasion is piled high with difficulty, and we must rise with the occasion. As our case is new, so we must think anew and act anew. |
| 40 | Bill Clinton | 1993 | First Inaugural Address | Today we celebrate the mystery of American renewal. This ceremony is held in the depth of winter. But, by the words we speak and the faces we show the world, we force the spring. |
| 41 | George Washington | 1796 | Farewell Address | It is our true policy to steer clear of permanent alliances with any portion of the foreign world. |
| 42 | Ronald Reagan | 1982 | Address to the British Parliament (Westminster) | What I am describing now is a plan and a hope for the long term—the march of freedom and democracy which will leave Marxism-Leninism on the ash heap of history as it has left other tyrannies which stifle the freedom and muzzle the self-expression of the people. |
| 43 | Franklin D. Roosevelt | 1945 | Undelivered Jefferson Day address | The only limit to our realization of tomorrow will be our doubts of today. Let us move forward with strong and active faith. |
| 44 | Franklin D. Roosevelt | 1937 | Second Inaugural Address | I see one-third of a nation ill-housed, ill-clad, ill-nourished. It is not in despair that I paint you that picture. I paint it for you in hope—because the Nation, seeing and understanding the injustice in it, proposes to paint it out. |
| 45 | Ronald Reagan | 1989 | Farewell Address | In my mind it was a tall, proud city built on rocks stronger than oceans, windswept, God-blessed, and teeming with people of all kinds living in harmony and peace. |
| 46 | George W. Bush | 2001 | Address to a Joint Session of Congress after the September 11 attacks | Our grief has turned to anger, and anger to resolution. Whether we bring our enemies to justice, or bring justice to our enemies, justice will be done. |
| 47 | Barack Obama | 2009 | First Inaugural Address | On this day, we gather because we have chosen hope over fear, unity of purpose over conflict and discord. |
| 48 | Franklin D. Roosevelt | 1937 | Second Inaugural Address | The test of our progress is not whether we add more to the abundance of those who have much; it is whether we provide enough for those who have too little. |
| 49 | Donald Trump | 2017 | Inaugural Address | From this day forward, a new vision will govern our land. From this day forward, it's going to be only America first, America first. |
| 50 | Calvin Coolidge | 1925 | Address to the American Society of Newspaper Editors | The chief business of the American people is business. They are profoundly concerned with producing, buying, selling, investing and prospering in the world. |
| 51 | Lyndon B. Johnson | 1964 | State of the Union Address | This Administration today, here and now, declares unconditional war on poverty in America. I urge this Congress and all Americans to join with me in that effort. |
| 52 | Thomas Jefferson | 1801 | First Inaugural Address | Equal and exact justice to all men, of whatever state or persuasion, religious or political; peace, commerce, and honest friendship with all nations, entangling alliances with none. |
| 53 | Abraham Lincoln | 1860 | Cooper Union Address | Let us have faith that right makes might, and in that faith, let us, to the end, dare to do our duty as we understand it. |
| 54 | Ronald Reagan | 1984 | Remarks at the 40th anniversary of D-Day, Pointe du Hoc, France | These are the boys of Pointe du Hoc. These are the men who took the cliffs. These are the champions who helped free a continent. These are the heroes who helped end a war. |
| 55 | Jimmy Carter | 1979 | Address to the Nation on Energy and National Goals | It is a crisis of confidence. It is a crisis that strikes at the very heart and soul and spirit of our national will. |
| 56 | Harry S. Truman | 1947 | Address to Congress on Greece and Turkey (Truman Doctrine) | I believe that it must be the policy of the United States to support free peoples who are resisting attempted subjugation by armed minorities or by outside pressures. |
| 57 | Dwight D. Eisenhower | 1953 | The Chance for Peace | Every gun that is made, every warship launched, every rocket fired signifies, in the final sense, a theft from those who hunger and are not fed, those who are cold and are not clothed. |
| 58 | Barack Obama | 2013 | Second Inaugural Address | We, the people, declare today that the most evident of truths—that all of us are created equal—is the star that guides us still; just as it guided our forebears through Seneca Falls, and Selma, and Stonewall. |
| 59 | Joe Biden | 2021 | Inaugural Address | This is America's day. This is democracy's day. A day of history and hope, of renewal and resolve. |
| 60 | George W. Bush | 2001 | Remarks at the National Day of Prayer and Remembrance Service | Our responsibility to history is already clear: to answer these attacks and rid the world of evil. |
| 61 | John F. Kennedy | 1963 | Radio and Television Report to the American People on Civil Rights | We are confronted primarily with a moral issue. It is as old as the Scriptures and is as clear as the American Constitution. |
| 62 | John F. Kennedy | 1961 | Inaugural Address | In the long history of the world, only a few generations have been granted the role of defending freedom in its hour of maximum danger. I do not shrink from this responsibility—I welcome it. |
| 63 | Franklin D. Roosevelt | 1933 | Fireside Chat on the Banking Crisis | I can assure you that it is safer to keep your money in a reopened bank than under the mattress. |
| 64 | Franklin D. Roosevelt | 1941 | Radio address on the war with Japan | We are going to win the war and we are going to win the peace that follows. |
| 65 | Ronald Reagan | 1981 | First Inaugural Address | We are a nation that has a government—not the other way around. And this makes us special among the nations of the earth. |
| 66 | Lyndon B. Johnson | 1963 | Address to a Joint Session of Congress after the assassination of President Kennedy | We have talked long enough in this country about equal rights. We have talked for one hundred years or more. It is time now to write the next chapter, and to write it in the books of law. |
| 67 | Lyndon B. Johnson | 1963 | Address to a Joint Session of Congress after the assassination of President Kennedy | All I have I would have given gladly not to be standing here today. The greatest leader of our time has been struck down by the foulest deed of our time. |
| 68 | Richard Nixon | 1969 | Inaugural Address | We cannot learn from one another until we stop shouting at one another—until we speak quietly enough so that our words can be heard as well as our voices. |
| 69 | Richard Nixon | 1969 | Telephone call to the Apollo 11 astronauts on the Moon | Hello, Neil and Buzz. I am talking to you by telephone from the Oval Room at the White House, and this certainly has to be the most historic telephone call ever made from the White House. |
| 70 | Richard Nixon | 1974 | Address to the Nation announcing his resignation | I have never been a quitter. To leave office before my term is completed is abhorrent to every instinct in my body. |
| 71 | Donald Trump | 2025 | Inaugural Address | The golden age of America begins right now. From this day forward, our country will flourish and be respected again all over the world. |
| 72 | Barack Obama | 2012 | Remarks at the Sandy Hook interfaith vigil | We can't tolerate this anymore. These tragedies must end. And to end them, we must change. |
| 73 | Barack Obama | 2015 | Eulogy for Rev. Clementa Pinckney | According to the Christian tradition, grace is not earned. Grace is not merited. It's not something we deserve. Rather, grace is the free and benevolent favor of God. |
| 74 | Dwight D. Eisenhower | 1953 | First Inaugural Address | Whatever America hopes to bring to pass in the world must first come to pass in the heart of America. |
| 75 | Bill Clinton | 1995 | Remarks at the Oklahoma City bombing memorial service | Let us let our own children know that we will stand against the forces of fear. When there is talk of hatred, let us stand up and talk against it. |
| 76 | Bill Clinton | 1993 | First Inaugural Address | There is nothing wrong with America that cannot be cured by what is right with America. |
| 77 | John F. Kennedy | 1961 | Inaugural Address | Let us go forth to lead the land we love, asking His blessing and His help, but knowing that here on earth God's work must truly be our own. |
| 78 | John F. Kennedy | 1961 | Address to the United Nations General Assembly | The weapons of war must be abolished before they abolish us. |
| 79 | John F. Kennedy | 1962 | Commencement Address at Yale University | For the great enemy of the truth is very often not the lie—deliberate, contrived, and dishonest—but the myth, persistent, persuasive, and unrealistic. |
| 80 | Ronald Reagan | 1988 | Address at Moscow State University | Freedom is the recognition that no single person, no single authority or government has a monopoly on the truth, but that every individual life is infinitely precious. |
| 81 | Dwight D. Eisenhower | 1961 | Farewell Address | As we peer into society's future, we—you and I, and our government—must avoid the impulse to live only for today, plundering, for our own ease and convenience, the precious resources of tomorrow. |
| 82 | Franklin D. Roosevelt | 1945 | Fourth Inaugural Address | We have learned that we cannot live alone, at peace; that our own well-being is dependent on the well-being of other nations far away. We have learned that we must live as men and not as ostriches, nor as dogs in the manger. |
| 83 | George H. W. Bush | 1991 | Address to the Nation announcing allied military action in the Persian Gulf | We have before us the opportunity to forge for ourselves and for future generations a new world order—a world where the rule of law, not the law of the jungle, governs the conduct of nations. |
| 84 | Lyndon B. Johnson | 1964 | Remarks at the University of Michigan (Great Society) | The Great Society rests on abundance and liberty for all. It demands an end to poverty and racial injustice, to which we are totally committed in our time. |
| 85 | Jimmy Carter | 1977 | Address to the Nation on Energy | This difficult effort will be the moral equivalent of war, except that we will be uniting our efforts to build and not to destroy. |
| 86 | Joe Biden | 2021 | Inaugural Address | Today, on this January day, my whole soul is in this: Bringing America together, uniting our people, uniting our nation. |
| 87 | Gerald Ford | 1974 | Address to a Joint Session of Congress | A government big enough to give you everything you want is a government big enough to take from you everything you have. |
| 88 | Warren G. Harding | 1920 | Address in Boston (“Readjustment”) | America's present need is not heroics, but healing; not nostrums, but normalcy; not revolution, but restoration; not agitation, but adjustment; not surgery, but serenity. |
| 89 | Theodore Roosevelt | 1910 | The New Nationalism (Osawatomie speech) | I recognize the right and duty of this generation to develop and use the natural resources of our land; but I do not recognize the right to waste them, or to rob, by wasteful use, the generations that come after us. |
| 90 | Barack Obama | 2009 | Nobel Peace Prize acceptance speech | Make no mistake: Evil does exist in the world. A nonviolent movement could not have halted Hitler's armies. |
| 91 | Jimmy Carter | 1977 | Inaugural Address | Our nation can be strong abroad only if it is strong at home. |
| 92 | Lyndon B. Johnson | 1965 | Special Message to Congress: The American Promise | I speak tonight for the dignity of man and the destiny of democracy. I urge every member of both parties, Americans of all religions and of all colors, from every section of this country, to join me in that cause. |
| 93 | Franklin D. Roosevelt | 1937 | Second Inaugural Address | We have always known that heedless self-interest was bad morals; we know now that it is bad economics. |
| 94 | Harry S. Truman | 1953 | Farewell Address | I suppose that history will remember my term in office as the years when the “cold war” began to overshadow our lives. |
| 95 | Joe Biden | 2021 | Inaugural Address | I will be a President for all Americans—all Americans. And I promise you, I will fight as hard for those who did not support me as for those who did. |
| 96 | Abraham Lincoln | 1865 | Second Inaugural Address | Fondly do we hope—fervently do we pray—that this mighty scourge of war may speedily pass away. |
| 97 | George Washington | 1789 | First Inaugural Address | The preservation of the sacred fire of liberty and the destiny of the republican model of government are justly considered, perhaps, as deeply, as finally, staked on the experiment entrusted to the hands of the American people. |
| 98 | George H. W. Bush | 1989 | Inaugural Address | We know what works: Freedom works. We know what's right: Freedom is right. |
| 99 | Abraham Lincoln | 1838 | Lyceum Address | If destruction be our lot, we must ourselves be its author and finisher. As a nation of freemen, we must live through all time, or die by suicide. |
| 100 | Dwight D. Eisenhower | 1961 | Farewell Address | Only an alert and knowledgeable citizenry can compel the proper meshing of the huge industrial and military machinery of defense with our peaceful methods and goals, so that security and liberty may prosper together. |
