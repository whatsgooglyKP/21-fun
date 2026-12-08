"""Candidate presidential quotes for the pool, listed in OUR ESTIMATED order of public recognition (1 = most).

Each entry: id, president, work, date (YYYY-MM-DD), kind, basis ("fed" | "fedage" | "age"), delivery
("spoken" | "written"), source = ("aps", "MM-DD-YYYY", "title keyword") | ("url", "https://..."), text.
scripts/verify_pool_sources.py downloads each source and checks the text word for word. Only entries that
pass are kept; build_presidential_pool.py then writes app/content/phrase_pool.json (ranks 1..100).
"""
E = []


def add(id, president, work, date, kind, basis, delivery, source, text):
    E.append(dict(id=id, president=president, work=work, date=date, kind=kind, basis=basis, delivery=delivery,
                  source=source, text=text))


JFK, LIN, FDR, RR, TR = "John F. Kennedy", "Abraham Lincoln", "Franklin D. Roosevelt", "Ronald Reagan", "Theodore Roosevelt"
GWB, GHW, WJC, BHO, LBJ = "George W. Bush", "George H. W. Bush", "Bill Clinton", "Barack Obama", "Lyndon B. Johnson"
DDE, HST, RMN, GRF, JEC = "Dwight D. Eisenhower", "Harry S. Truman", "Richard Nixon", "Gerald Ford", "Jimmy Carter"
GW, TJ, WW, DJT, JRB, CC, WGH = "George Washington", "Thomas Jefferson", "Woodrow Wilson", "Donald Trump", "Joe Biden", "Calvin Coolidge", "Warren G. Harding"

add("jfk-ask-not", JFK, "Inaugural Address", "1961-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1961", "inaugural address"),
    "And so, my fellow Americans: ask not what your country can do for you—ask what you can do for your country.")
add("lincoln-gettysburg-open", LIN, "Gettysburg Address", "1863-11-19", "address", "fedage", "spoken", ("url", "https://www.abrahamlincolnonline.org/lincoln/speeches/gettysburg.htm"),
    "Four score and seven years ago our fathers brought forth on this continent, a new nation, conceived in Liberty, and dedicated to the proposition that all men are created equal.")
add("fdr-fear", FDR, "First Inaugural Address", "1933-03-04", "inaugural", "fed", "spoken", ("url", "https://avalon.law.yale.edu/20th_century/froos1.asp"),
    "So, first of all, let me assert my firm belief that the only thing we have to fear is fear itself—nameless, unreasoning, unjustified terror which paralyzes needed efforts to convert retreat into advance.")
add("reagan-wall", RR, "Remarks at the Brandenburg Gate, Berlin", "1987-06-12", "speech", "fed", "spoken", ("url", "https://teachingamericanhistory.org/document/speech-at-brandenburg-gate"),
    "General Secretary Gorbachev, if you seek peace, if you seek prosperity for the Soviet Union and Eastern Europe, if you seek liberalization: Come here to this gate! Mr. Gorbachev, open this gate! Mr. Gorbachev, tear down this wall!")
add("fdr-infamy", FDR, "Address to Congress Requesting a Declaration of War with Japan", "1941-12-08", "address", "fed", "spoken", ("aps", "12-08-1941", "declaration of war"),
    "Yesterday, December 7, 1941—a date which will live in infamy—the United States of America was suddenly and deliberately attacked by naval and air forces of the Empire of Japan.")
add("jfk-moon", JFK, "Address at Rice University on the Nation's Space Effort", "1962-09-12", "speech", "fed", "spoken", ("aps", "09-12-1962", "rice university"),
    "We choose to go to the Moon. We choose to go to the Moon in this decade and do the other things, not because they are easy, but because they are hard.")
add("lincoln-gettysburg-close", LIN, "Gettysburg Address", "1863-11-19", "address", "fedage", "spoken", ("url", "https://www.abrahamlincolnonline.org/lincoln/speeches/gettysburg.htm"),
    "We here highly resolve that these dead shall not have died in vain, that this nation, under God, shall have a new birth of freedom, and that government of the people, by the people, for the people, shall not perish from the earth.")
add("nixon-crook", RMN, "Question-and-answer session with the Associated Press Managing Editors", "1973-11-17", "remarks", "fed", "spoken", ("aps", "11-17-1973", "associated press"),
    "People have got to know whether or not their President is a crook. Well, I am not a crook. I have earned everything I have got.")
add("lincoln-house-divided", LIN, "House Divided speech", "1858-06-16", "speech", "age", "spoken", ("url", "https://www.nps.gov/liho/learn/historyculture/housedivided.htm"),
    "A house divided against itself cannot stand. I believe this government cannot endure, permanently half slave and half free.")
add("obama-yes-we-can", BHO, "Farewell Address", "2017-01-10", "address", "fed", "spoken", ("aps", "01-10-2017", "farewell"),
    "A creed at the core of every American whose story is not yet written: Yes we can. Yes we did. Yes we can.")  # context window decided after reading the source
add("tr-big-stick", TR, "Speech at the Minnesota State Fair", "1901-09-02", "speech", "age", "spoken", ("url", "https://speakola.com/political/theodore-roosevelt-big-stick-minnesota-fair-1901"),
    "A good many of you are probably acquainted with the old proverb: “Speak softly and carry a big stick—you will go far.” If a man continually blusters, if he lacks civility, a big stick will not save him from trouble.")
add("ford-nightmare", GRF, "Remarks on Taking the Oath of Office", "1974-08-09", "remarks", "fed", "spoken", ("aps", "08-09-1974", "oath of office"),
    "My fellow Americans, our long national nightmare is over. Our Constitution works; our great Republic is a government of laws and not of men. Here the people rule.")
add("bush-bullhorn", GWB, "Remarks to rescue workers at the World Trade Center site", "2001-09-14", "remarks", "fed", "spoken", ("aps", "09-14-2001", "world trade center"),
    "I can hear you! The rest of the world hears you! And the people who knocked these buildings down will hear all of us soon!")
add("truman-buck", HST, "Farewell Address", "1953-01-15", "address", "fed", "spoken", ("aps", "01-15-1953", "farewell"),
    "The President—whoever he is—has to decide. He can't pass the buck to anybody. No one else can do the deciding for him. That's his job.")
add("tr-arena", TR, "Citizenship in a Republic (Sorbonne speech)", "1910-04-23", "speech", "age", "spoken", ("url", "https://en.wikisource.org/wiki/Citizenship_in_a_Republic"),
    "The credit belongs to the man who is actually in the arena, whose face is marred by dust and sweat and blood; who strives valiantly; who errs, who comes short again and again.")
add("ike-complex", DDE, "Farewell Address", "1961-01-17", "address", "fed", "spoken", ("url", "https://www.archives.gov/milestone-documents/president-dwight-d-eisenhowers-farewell-address"),
    "In the councils of government, we must guard against the acquisition of unwarranted influence, whether sought or unsought, by the military-industrial complex. The potential for the disastrous rise of misplaced power exists and will persist.")
add("lincoln-malice", LIN, "Second Inaugural Address", "1865-03-04", "inaugural", "fedage", "spoken", ("url", "https://avalon.law.yale.edu/19th_century/lincoln2.asp"),
    "With malice toward none, with charity for all, with firmness in the right, as God gives us to see the right, let us strive on to finish the work we are in, to bind up the nation's wounds.")
add("clinton-big-government", WJC, "State of the Union Address", "1996-01-23", "state-of-the-union", "fed", "spoken", ("aps", "01-23-1996", "state of the union"),
    "The era of big Government is over. But we cannot go back to the time when our citizens were left to fend for themselves.")
add("reagan-problem", RR, "First Inaugural Address", "1981-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1981", "inaugural address"),
    "In this present crisis, government is not the solution to our problem; government is the problem. From time to time we've been tempted to believe that society has become too complex to be managed by self-rule.")
add("jfk-any-price", JFK, "Inaugural Address", "1961-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1961", "inaugural address"),
    "Let every nation know, whether it wishes us well or ill, that we shall pay any price, bear any burden, meet any hardship, support any friend, oppose any foe to assure the survival and the success of liberty.")
add("bush-with-us", GWB, "Address to a Joint Session of Congress after the September 11 attacks", "2001-09-20", "address", "fed", "spoken", ("aps", "09-20-2001", "joint session response"),
    "Either you are with us, or you are with the terrorists. From this day forward, any nation that continues to harbor or support terrorism will be regarded by the United States as a hostile regime.")
add("bush-axis", GWB, "State of the Union Address", "2002-01-29", "state-of-the-union", "fed", "spoken", ("aps", "01-29-2002", "state of the union"),
    "States like these, and their terrorist allies, constitute an axis of evil, arming to threaten the peace of the world.")
add("wilson-safe", WW, "War Message to Congress", "1917-04-02", "address", "fedage", "spoken", ("aps", "04-02-1917", "war"),
    "The world must be made safe for democracy. Its peace must be planted upon the tested foundations of political liberty.")
add("bush41-points", GHW, "Inaugural Address", "1989-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1989", "inaugural address"),
    "I have spoken of a thousand points of light, of all the community organizations that are spread like stars throughout the Nation, doing good.")
add("jfk-torch", JFK, "Inaugural Address", "1961-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1961", "inaugural address"),
    "Let the word go forth from this time and place, to friend and foe alike, that the torch has been passed to a new generation of Americans—born in this century, tempered by war, disciplined by a hard and bitter peace, proud of our ancient heritage.")
add("lincoln-angels", LIN, "First Inaugural Address", "1861-03-04", "inaugural", "fedage", "spoken", ("url", "https://avalon.law.yale.edu/19th_century/lincoln1.asp"),
    "The mystic chords of memory, stretching from every battlefield and patriot grave to every living heart and hearthstone all over this broad land, will yet swell the chorus of the Union, when again touched, as surely they will be, by the better angels of our nature.")
add("fdr-arsenal", FDR, "Fireside Chat on National Security (“Arsenal of Democracy”)", "1940-12-29", "address", "fed", "spoken", ("aps", "12-29-1940", "fireside"),
    "We must be the great arsenal of democracy. For us this is an emergency as serious as war itself.")
add("fdr-four-freedoms", FDR, "State of the Union Address (Four Freedoms)", "1941-01-06", "state-of-the-union", "fed", "spoken", ("aps", "01-06-1941", "annual message"),
    "In the future days, which we seek to make secure, we look forward to a world founded upon four essential human freedoms. The first is freedom of speech and expression—everywhere in the world.")
add("lbj-no-seek", LBJ, "Address to the Nation on Vietnam and his decision not to seek reelection", "1968-03-31", "address", "fed", "spoken", ("aps", "03-31-1968", "vietnam"),
    "I shall not seek, and I will not accept, the nomination of my party for another term as your President.")
add("obama-bin-laden", BHO, "Remarks on the death of Osama bin Laden", "2011-05-01", "remarks", "fed", "spoken", ("aps", "05-01-2011", "bin laden"),
    "Tonight, I can report to the American people and to the world that the United States has conducted an operation that killed Osama bin Laden, the leader of al Qaeda.")
add("reagan-challenger", RR, "Address to the Nation on the Challenger disaster", "1986-01-28", "address", "fed", "spoken", ("aps", "01-28-1986", "address nation explosion"),
    "The future doesn't belong to the fainthearted; it belongs to the brave. The Challenger crew was pulling us into the future, and we'll continue to follow them.")
add("jfk-negotiate", JFK, "Inaugural Address", "1961-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1961", "inaugural address"),
    "Let us begin anew—remembering on both sides that civility is not a sign of weakness, and sincerity is always subject to proof. Let us never negotiate out of fear. But let us never fear to negotiate.")
add("nixon-silent-majority", RMN, "Address to the Nation on the War in Vietnam", "1969-11-03", "address", "fed", "spoken", ("aps", "11-03-1969", "address nation war vietnam"),
    "And so tonight—to you, the great silent majority of my fellow Americans—I ask for your support.")
add("jefferson-republicans", TJ, "First Inaugural Address", "1801-03-04", "inaugural", "fedage", "spoken", ("url", "https://avalon.law.yale.edu/19th_century/jefinau1.asp"),
    "Every difference of opinion is not a difference of principle. We have called by different names brethren of the same principle. We are all Republicans, we are all Federalists.")
add("bush-decider", GWB, "Remarks on the nomination of Rob Portman, with questions from reporters", "2006-04-18", "remarks", "fed", "spoken", ("aps", "04-18-2006", "nomination portman"),
    "I hear the voices, and I read the front page, and I know the speculation. But I'm the decider, and I decide what is best.")
add("jfk-small-planet", JFK, "Commencement Address at American University", "1963-06-10", "speech", "fed", "spoken", ("aps", "06-10-1963", "american university"),
    "For, in the final analysis, our most basic common link is that we all inhabit this small planet. We all breathe the same air. We all cherish our children's future. And we are all mortal.")
add("lincoln-think-anew", LIN, "Annual Message to Congress", "1862-12-01", "address", "fedage", "written", ("aps", "12-01-1862", "annual message"),
    "The dogmas of the quiet past are inadequate to the stormy present. The occasion is piled high with difficulty, and we must rise with the occasion. As our case is new, so we must think anew and act anew.")
add("clinton-renewal", WJC, "First Inaugural Address", "1993-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1993", "inaugural address"),
    "Today we celebrate the mystery of American renewal. This ceremony is held in the depth of winter. But, by the words we speak and the faces we show the world, we force the spring.")
add("washington-alliances", GW, "Farewell Address", "1796-09-19", "address", "fedage", "written", ("url", "https://avalon.law.yale.edu/18th_century/washing.asp"),
    "It is our true policy to steer clear of permanent alliances with any portion of the foreign world.")
add("fdr-doubts", FDR, "Undelivered Jefferson Day address", "1945-04-13", "address", "fed", "written", ("aps", "04-13-1945", "jefferson day"),
    "The only limit to our realization of tomorrow will be our doubts of today. Let us move forward with strong and active faith.")
add("fdr-one-third", FDR, "Second Inaugural Address", "1937-01-20", "inaugural", "fed", "spoken", ("url", "https://avalon.law.yale.edu/20th_century/froos2.asp"),
    "I see one-third of a nation ill-housed, ill-clad, ill-nourished. It is not in despair that I paint you that picture. I paint it for you in hope—because the Nation, seeing and understanding the injustice in it, proposes to paint it out.")
add("reagan-shining-city", RR, "Farewell Address", "1989-01-11", "address", "fed", "spoken", ("aps", "01-11-1989", "farewell"),
    "In my mind it was a tall, proud city built on rocks stronger than oceans, windswept, God-blessed, and teeming with people of all kinds living in harmony and peace.")
add("bush-resolution", GWB, "Address to a Joint Session of Congress after the September 11 attacks", "2001-09-20", "address", "fed", "spoken", ("aps", "09-20-2001", "joint session response"),
    "Our grief has turned to anger, and anger to resolution. Whether we bring our enemies to justice, or bring justice to our enemies, justice will be done.")
add("obama-hope-over-fear", BHO, "First Inaugural Address", "2009-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-2009", "inaugural address"),
    "On this day, we gather because we have chosen hope over fear, unity of purpose over conflict and discord.")
add("fdr-test-of-progress", FDR, "Second Inaugural Address", "1937-01-20", "inaugural", "fed", "spoken", ("url", "https://avalon.law.yale.edu/20th_century/froos2.asp"),
    "The test of our progress is not whether we add more to the abundance of those who have much; it is whether we provide enough for those who have too little.")
add("trump-america-first", DJT, "Inaugural Address", "2017-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-2017", "inaugural address"),
    "From this day forward, a new vision will govern our land. From this day forward, it's going to be only America first, America first.")
add("coolidge-business", CC, "Address to the American Society of Newspaper Editors", "1925-01-17", "speech", "fedage", "spoken", ("aps", "01-17-1925", "newspaper"),
    "The chief business of the American people is business. They are profoundly concerned with producing, buying, selling, investing and prospering in the world.")
add("lbj-poverty", LBJ, "State of the Union Address", "1964-01-08", "state-of-the-union", "fed", "spoken", ("aps", "01-08-1964", "state of the union"),
    "This Administration today, here and now, declares unconditional war on poverty in America. I urge this Congress and all Americans to join with me in that effort.")
add("jefferson-entangling", TJ, "First Inaugural Address", "1801-03-04", "inaugural", "fedage", "spoken", ("url", "https://avalon.law.yale.edu/19th_century/jefinau1.asp"),
    "Equal and exact justice to all men, of whatever state or persuasion, religious or political; peace, commerce, and honest friendship with all nations, entangling alliances with none.")
add("lincoln-right-makes-might", LIN, "Cooper Union Address", "1860-02-27", "speech", "age", "spoken", ("url", "https://www.abrahamlincolnonline.org/lincoln/speeches/cooper.htm"),
    "Let us have faith that right makes might, and in that faith, let us, to the end, dare to do our duty as we understand it.")
add("reagan-pointe-du-hoc", RR, "Remarks at the 40th anniversary of D-Day, Pointe du Hoc, France", "1984-06-06", "remarks", "fed", "spoken", ("aps", "06-06-1984", "commemorating 40th anniversary normandy"),
    "These are the boys of Pointe du Hoc. These are the men who took the cliffs. These are the champions who helped free a continent. These are the heroes who helped end a war.")
add("carter-crisis", JEC, "Address to the Nation on Energy and National Goals", "1979-07-15", "address", "fed", "spoken", ("aps", "07-15-1979", "energy"),
    "It is a crisis of confidence. It is a crisis that strikes at the very heart and soul and spirit of our national will.")
add("truman-doctrine", HST, "Address to Congress on Greece and Turkey (Truman Doctrine)", "1947-03-12", "address", "fed", "spoken", ("aps", "03-12-1947", "greece"),
    "I believe that it must be the policy of the United States to support free peoples who are resisting attempted subjugation by armed minorities or by outside pressures.")
add("ike-cross-of-iron", DDE, "The Chance for Peace", "1953-04-16", "address", "fed", "spoken", ("aps", "04-16-1953", "chance for peace"),
    "Every gun that is made, every warship launched, every rocket fired signifies, in the final sense, a theft from those who hunger and are not fed, those who are cold and are not clothed.")
add("obama-seneca-selma", BHO, "Second Inaugural Address", "2013-01-21", "inaugural", "fed", "spoken", ("aps", "01-21-2013", "inaugural address"),
    "We, the people, declare today that the most evident of truths—that all of us are created equal—is the star that guides us still; just as it guided our forebears through Seneca Falls, and Selma, and Stonewall.")
add("biden-democracy-day", JRB, "Inaugural Address", "2021-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-2021", "inaugural address"),
    "This is America's day. This is democracy's day. A day of history and hope, of renewal and resolve.")
add("bush-cathedral", GWB, "Remarks at the National Day of Prayer and Remembrance Service", "2001-09-14", "remarks", "fed", "spoken", ("aps", "09-14-2001", "prayer and remembrance"),
    "Our responsibility to history is already clear: to answer these attacks and rid the world of evil.")
add("jfk-moral-issue", JFK, "Radio and Television Report to the American People on Civil Rights", "1963-06-11", "address", "fed", "spoken", ("aps", "06-11-1963", "civil rights"),
    "We are confronted primarily with a moral issue. It is as old as the Scriptures and is as clear as the American Constitution.")
add("jfk-hour-of-danger", JFK, "Inaugural Address", "1961-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1961", "inaugural address"),
    "In the long history of the world, only a few generations have been granted the role of defending freedom in its hour of maximum danger. I do not shrink from this responsibility—I welcome it.")
add("fdr-mattress", FDR, "Fireside Chat on the Banking Crisis", "1933-03-12", "address", "fed", "spoken", ("aps", "03-12-1933", "banking"),
    "I can assure you that it is safer to keep your money in a reopened bank than under the mattress.")
add("reagan-nation-government", RR, "First Inaugural Address", "1981-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1981", "inaugural address"),
    "We are a nation that has a government—not the other way around. And this makes us special among the nations of the earth.")
add("lbj-talked-long-enough", LBJ, "Address to a Joint Session of Congress after the assassination of President Kennedy", "1963-11-27", "address", "fed", "spoken", ("aps", "11-27-1963", "joint session"),
    "We have talked long enough in this country about equal rights. We have talked for one hundred years or more. It is time now to write the next chapter, and to write it in the books of law.")
add("washington-good-faith", GW, "Farewell Address", "1796-09-19", "address", "fedage", "written", ("url", "https://avalon.law.yale.edu/18th_century/washing.asp"),
    "Observe good faith and justice towards all nations; cultivate peace and harmony with all.")
add("nixon-lower-voices", RMN, "Inaugural Address", "1969-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1969", "inaugural address"),
    "We cannot learn from one another until we stop shouting at one another—until we speak quietly enough so that our words can be heard as well as our voices.")
add("nixon-apollo-call", RMN, "Telephone call to the Apollo 11 astronauts on the Moon", "1969-07-20", "remarks", "fed", "spoken", ("aps", "07-20-1969", "apollo"),
    "Hello, Neil and Buzz. I am talking to you by telephone from the Oval Room at the White House, and this certainly has to be the most historic telephone call ever made from the White House.")
add("nixon-quitter", RMN, "Address to the Nation announcing his resignation", "1974-08-08", "address", "fed", "spoken", ("aps", "08-08-1974", "resign"),
    "I have never been a quitter. To leave office before my term is completed is abhorrent to every instinct in my body.")
add("trump-golden-age", DJT, "Inaugural Address", "2025-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-2025", "inaugural address"),
    "The golden age of America begins right now. From this day forward, our country will flourish and be respected again all over the world.")
add("obama-newtown", BHO, "Remarks at the Sandy Hook interfaith vigil", "2012-12-16", "remarks", "fed", "spoken", ("aps", "12-16-2012", "newtown"),
    "We can't tolerate this anymore. These tragedies must end. And to end them, we must change.")
add("ike-heart-of-america", DDE, "First Inaugural Address", "1953-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1953", "inaugural address"),
    "Whatever America hopes to bring to pass in the world must first come to pass in the heart of America.")
add("clinton-okc", WJC, "Remarks at the Oklahoma City bombing memorial service", "1995-04-23", "remarks", "fed", "spoken", ("aps", "04-23-1995", "oklahoma"),
    "Let us let our own children know that we will stand against the forces of fear. When there is talk of hatred, let us stand up and talk against it.")
add("bush41-freedom-works", GHW, "Inaugural Address", "1989-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1989", "inaugural address"),
    "We know what works: Freedom works. We know what's right: Freedom is right.")
add("lbj-great-society", LBJ, "Remarks at the University of Michigan (Great Society)", "1964-05-22", "speech", "fed", "spoken", ("aps", "05-22-1964", "university michigan"),
    "The Great Society rests on abundance and liberty for all. It demands an end to poverty and racial injustice, to which we are totally committed in our time.")
add("jfk-sword-of-damocles", JFK, "Address to the United Nations General Assembly", "1961-09-25", "speech", "fed", "spoken", ("aps", "09-25-1961", "united nations"),
    "The weapons of war must be abolished before they abolish us.")
add("jfk-yale-myth", JFK, "Commencement Address at Yale University", "1962-06-11", "speech", "fed", "spoken", ("aps", "06-11-1962", "yale"),
    "For the great enemy of the truth is very often not the lie—deliberate, contrived, and dishonest—but the myth, persistent, persuasive, and unrealistic.")
add("reagan-moscow", RR, "Address at Moscow State University", "1988-05-31", "speech", "fed", "spoken", ("aps", "05-31-1988", "students faculty moscow state"),
    "Freedom is the recognition that no single person, no single authority or government has a monopoly on the truth, but that every individual life is infinitely precious.")
add("ike-alert-citizenry", DDE, "Farewell Address", "1961-01-17", "address", "fed", "spoken", ("url", "https://www.archives.gov/milestone-documents/president-dwight-d-eisenhowers-farewell-address"),
    "Only an alert and knowledgeable citizenry can compel the proper meshing of the huge industrial and military machinery of defense with our peaceful methods and goals, so that security and liberty may prosper together.")
add("carter-strong-at-home", JEC, "Inaugural Address", "1977-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1977", "inaugural address"),
    "Our nation can be strong abroad only if it is strong at home.")
add("carter-moral-equivalent", JEC, "Address to the Nation on Energy", "1977-04-18", "address", "fed", "spoken", ("aps", "04-18-1977", "energy"),
    "This difficult effort will be the moral equivalent of war, except that we will be uniting our efforts to build and not to destroy.")
add("ford-big-government", GRF, "Address to a Joint Session of Congress", "1974-08-12", "address", "fed", "spoken", ("aps", "08-12-1974", "joint session"),
    "A government big enough to give you everything you want is a government big enough to take from you everything you have.")
add("harding-normalcy", WGH, "Address in Boston (“Readjustment”)", "1920-05-14", "speech", "age", "spoken", ("url", "https://en.wikisource.org/wiki/Readjustment"),
    "America's present need is not heroics, but healing; not nostrums, but normalcy; not revolution, but restoration; not agitation, but adjustment; not surgery, but serenity.")
add("tr-conservation", TR, "The New Nationalism (Osawatomie speech)", "1910-08-31", "speech", "age", "spoken", ("url", "https://en.wikisource.org/wiki/The_New_Nationalism"),
    "I recognize the right and duty of this generation to develop and use the natural resources of our land; but I do not recognize the right to waste them, or to rob, by wasteful use, the generations that come after us.")
add("lincoln-hodges", LIN, "Letter to Albert G. Hodges", "1864-04-04", "letter", "fedage", "written", ("url", "https://www.abrahamlincolnonline.org/lincoln/speeches/hodges.htm"),
    "I am naturally anti-slavery. If slavery is not wrong, nothing is wrong. I can not remember when I did not so think, and feel.")
add("wilson-champions", WW, "War Message to Congress", "1917-04-02", "address", "fedage", "spoken", ("aps", "04-02-1917", "war"),
    "We are but one of the champions of the rights of mankind. We shall be satisfied when those rights have been made as secure as the faith and the freedom of nations can make them.")
add("fdr-bad-economics", FDR, "Second Inaugural Address", "1937-01-20", "inaugural", "fed", "spoken", ("url", "https://avalon.law.yale.edu/20th_century/froos2.asp"),
    "We have always known that heedless self-interest was bad morals; we know now that it is bad economics.")
add("truman-cold-war", HST, "Farewell Address", "1953-01-15", "address", "fed", "spoken", ("aps", "01-15-1953", "farewell"),
    "I suppose that history will remember my term in office as the years when the “cold war” began to overshadow our lives.")
add("biden-all-americans", JRB, "Inaugural Address", "2021-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-2021", "inaugural address"),
    "I will be a President for all Americans—all Americans. And I promise you, I will fight as hard for those who did not support me as for those who did.")
add("bush41-new-world-order", GHW, "Address to the Nation announcing allied military action in the Persian Gulf", "1991-01-16", "address", "fed", "spoken", ("aps", "01-16-1991", "persian gulf"),
    "We have before us the opportunity to forge for ourselves and for future generations a new world order—a world where the rule of law, not the law of the jungle, governs the conduct of nations.")
add("obama-nobel-evil", BHO, "Nobel Peace Prize acceptance speech", "2009-12-10", "speech", "fed", "spoken", ("aps", "12-10-2009", "nobel"),
    "Make no mistake: Evil does exist in the world. A nonviolent movement could not have halted Hitler's armies.")
add("clinton-nothing-wrong", WJC, "First Inaugural Address", "1993-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1993", "inaugural address"),
    "There is nothing wrong with America that cannot be cured by what is right with America.")
add("lbj-dignity-of-man", LBJ, "Special Message to Congress: The American Promise", "1965-03-15", "address", "fed", "spoken", ("aps", "03-15-1965", "american promise"),
    "I speak tonight for the dignity of man and the destiny of democracy. I urge every member of both parties, Americans of all religions and of all colors, from every section of this country, to join me in that cause.")
add("carter-more-not-better", JEC, "Inaugural Address", "1977-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1977", "inaugural address"),
    "We have learned that more is not necessarily better, that even our great Nation has its recognized limits, and that we can neither answer all questions nor solve all problems.")
add("lincoln-lyceum", LIN, "Lyceum Address", "1838-01-27", "speech", "age", "spoken", ("url", "https://www.abrahamlincolnonline.org/lincoln/speeches/lyceum.htm"),
    "If destruction be our lot, we must ourselves be its author and finisher. As a nation of freemen, we must live through all time, or die by suicide.")
add("jefferson-majority", TJ, "First Inaugural Address", "1801-03-04", "inaugural", "fedage", "spoken", ("url", "https://avalon.law.yale.edu/19th_century/jefinau1.asp"),
    "All, too, will bear in mind this sacred principle, that though the will of the majority is in all cases to prevail, that will to be rightful must be reasonable; that the minority possess their equal rights, which equal law must protect, and to violate would be oppression.")
add("nixon-peacemaker", RMN, "Inaugural Address", "1969-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1969", "inaugural address"),
    "The greatest honor history can bestow is the title of peacemaker.")
add("ford-prayers", GRF, "Remarks on Taking the Oath of Office", "1974-08-09", "remarks", "fed", "spoken", ("aps", "08-09-1974", "oath of office"),
    "I am acutely aware that you have not elected me as your President by your ballots, and so I ask you to confirm me as your President with your prayers.")
add("washington-sacred-fire", GW, "First Inaugural Address", "1789-04-30", "inaugural", "fedage", "spoken", ("aps", "04-30-1789", "inaugural address"),
    "The preservation of the sacred fire of liberty and the destiny of the republican model of government are justly considered, perhaps, as deeply, as finally, staked on the experiment entrusted to the hands of the American people.")
add("wilson-open-covenants", WW, "Fourteen Points Address to Congress", "1918-01-08", "address", "fedage", "spoken", ("aps", "01-08-1918", "conditions of peace"),
    "Open covenants of peace, openly arrived at, after which there shall be no private international understandings of any kind but diplomacy shall proceed always frankly and in the public view.")
add("adams-honest-wise", "John Adams", "Letter to Abigail Adams", "1800-11-02", "letter", "fedage", "written", ("url", "https://www.masshist.org/digitaladams/archive/doc?id=L18001102ja"),
    "May none but honest and wise men ever rule under this roof.")

add("jfk-gods-work", JFK, "Inaugural Address", "1961-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1961", "inaugural address"),
    "Let us go forth to lead the land we love, asking His blessing and His help, but knowing that here on earth God's work must truly be our own.")
add("reagan-ash-heap", RR, "Address to the British Parliament (Westminster)", "1982-06-08", "speech", "fed", "spoken", ("aps", "06-08-1982", "british parliament"),
    "What I am describing now is a plan and a hope for the long term—the march of freedom and democracy which will leave Marxism-Leninism on the ash heap of history as it has left other tyrannies which stifle the freedom and muzzle the self-expression of the people.")
add("bush41-will-not-stand", GHW, "Remarks on the Iraqi invasion of Kuwait", "1990-08-05", "remarks", "fed", "spoken", ("aps", "08-05-1990", "exchange reporters kuwait"),
    "This will not stand. This will not stand, this aggression against Kuwait.")
add("lbj-all-i-have", LBJ, "Address to a Joint Session of Congress after the assassination of President Kennedy", "1963-11-27", "address", "fed", "spoken", ("aps", "11-27-1963", "joint session"),
    "All I have I would have given gladly not to be standing here today. The greatest leader of our time has been struck down by the foulest deed of our time.")
add("ike-plundering", DDE, "Farewell Address", "1961-01-17", "address", "fed", "spoken", ("url", "https://www.archives.gov/milestone-documents/president-dwight-d-eisenhowers-farewell-address"),
    "As we peer into society's future, we—you and I, and our government—must avoid the impulse to live only for today, plundering, for our own ease and convenience, the precious resources of tomorrow.")
add("fdr-win-the-peace", FDR, "Radio address on the war with Japan", "1941-12-09", "address", "fed", "spoken", ("aps", "12-09-1941", "fireside"),
    "We are going to win the war and we are going to win the peace that follows.")
add("fdr-ostriches", FDR, "Fourth Inaugural Address", "1945-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-1945", "inaugural address"),
    "We have learned that we cannot live alone, at peace; that our own well-being is dependent on the well-being of other nations far away. We have learned that we must live as men and not as ostriches, nor as dogs in the manger.")
add("hoover-bright-hope", "Herbert Hoover", "Inaugural Address", "1929-03-04", "inaugural", "fedage", "spoken", ("aps", "03-04-1929", "inaugural address"),
    "I have no fears for the future of our country. It is bright with hope.")
add("obama-grace", BHO, "Eulogy for Rev. Clementa Pinckney", "2015-06-26", "remarks", "fed", "spoken", ("aps", "06-26-2015", "pinckney"),
    "According to the Christian tradition, grace is not earned. Grace is not merited. It's not something we deserve. Rather, grace is the free and benevolent favor of God.")
add("biden-whole-soul", JRB, "Inaugural Address", "2021-01-20", "inaugural", "fed", "spoken", ("aps", "01-20-2021", "inaugural address"),
    "Today, on this January day, my whole soul is in this: Bringing America together, uniting our people, uniting our nation.")
add("lincoln-scourge", LIN, "Second Inaugural Address", "1865-03-04", "inaugural", "fedage", "spoken", ("url", "https://avalon.law.yale.edu/19th_century/lincoln2.asp"),
    "Fondly do we hope—fervently do we pray—that this mighty scourge of war may speedily pass away.")
add("lincoln-little-note", LIN, "Gettysburg Address", "1863-11-19", "address", "fedage", "spoken", ("url", "https://www.abrahamlincolnonline.org/lincoln/speeches/gettysburg.htm"),
    "The world will little note, nor long remember what we say here, but it can never forget what they did here.")

# Our estimated recognition order (1 = most widely recognized by the general U.S. public). A judgment call, not survey data.
# The first 100 become the pool; the rest are verified but cut (less recognized) to keep exactly 100.
ORDER = """jfk-ask-not lincoln-gettysburg-open fdr-fear reagan-wall fdr-infamy jfk-moon lincoln-gettysburg-close nixon-crook
lincoln-house-divided obama-yes-we-can tr-big-stick ford-nightmare bush-bullhorn truman-buck tr-arena ike-complex lincoln-malice
clinton-big-government reagan-problem jfk-any-price bush-with-us bush-axis wilson-safe bush41-points jfk-torch lincoln-angels
fdr-arsenal fdr-four-freedoms lbj-no-seek obama-bin-laden reagan-challenger lincoln-little-note jfk-negotiate nixon-silent-majority
bush41-will-not-stand jefferson-republicans bush-decider jfk-small-planet lincoln-think-anew clinton-renewal washington-alliances
reagan-ash-heap fdr-doubts fdr-one-third reagan-shining-city bush-resolution obama-hope-over-fear fdr-test-of-progress
trump-america-first coolidge-business lbj-poverty jefferson-entangling lincoln-right-makes-might reagan-pointe-du-hoc carter-crisis
truman-doctrine ike-cross-of-iron obama-seneca-selma biden-democracy-day bush-cathedral jfk-moral-issue jfk-hour-of-danger
fdr-mattress fdr-win-the-peace reagan-nation-government lbj-talked-long-enough lbj-all-i-have nixon-lower-voices nixon-apollo-call
nixon-quitter trump-golden-age obama-newtown obama-grace ike-heart-of-america clinton-okc clinton-nothing-wrong jfk-gods-work
jfk-sword-of-damocles jfk-yale-myth reagan-moscow ike-plundering fdr-ostriches bush41-new-world-order lbj-great-society
carter-moral-equivalent biden-whole-soul ford-big-government harding-normalcy tr-conservation obama-nobel-evil carter-strong-at-home
lbj-dignity-of-man fdr-bad-economics truman-cold-war biden-all-americans lincoln-scourge washington-sacred-fire bush41-freedom-works
lincoln-lyceum ike-alert-citizenry
carter-more-not-better ford-prayers jefferson-majority wilson-champions hoover-bright-hope lincoln-hodges wilson-open-covenants
nixon-peacemaker washington-good-faith adams-honest-wise""".split()
POOL_SIZE = 100
