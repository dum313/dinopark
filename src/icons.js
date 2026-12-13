// Small, self-contained illustrations. Each copy owns its gradient IDs.
function icon(name) {
  const prefix = 'dinopic-' + (icon.serial = 1 + (icon.serial || 0)) + '-';
  let defs = '', i = 0, body = '';
  const grad = (...colors) => {
    const id = prefix + (++i);
    defs += '<linearGradient id="'+id+'" x1=".36" y1="0" x2=".55" y2="1">'
      + colors.map((c,n) => '<stop offset="'+n/(colors.length-1)+'" stop-color="'+c+'"/>').join('')
      + '</linearGradient>';
    return 'url(#'+id+')';
  };
  const path = (d, fill, stroke='none', w=4) =>
    '<path d="'+d+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+w+'"/>';
  const line = (d, stroke, w=4) => path(d,'none',stroke,w);
  const dot = (x,y,r,fill,stroke='none',w=3) =>
    '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+w+'"/>';
  const group = (t,content) => '<g transform="'+t+'">'+content+'</g>';
  const ink='#15486b', berry='#352c7b', white='#fff', warm='#8e3821', pine='#125a38';
  const blue = () => grad('#86f6ff','#24cffa','#1289eb','#1666c9');
  const red = () => grad('#ffad58','#ff6951','#e3313e');
  const spark = (x,y,r) => dot(x,y,r,'#ffffffda');
  const leaf = () =>
    path('M21 75C8 47 30 22 58 19Q75 17 84 8Q89 5 91 12C98 55 76 90 31 81Z',grad('#e7fa42','#9ee82a','#4fcb30','#1aab5f'),pine)
    + path('M26 77Q55 48 85 22Q81 47 67 62C56 75 43 77 26 77Z','#13853755')
    + line('M8 92Q33 61 71 36',pine,7)
    + line('M30 70L32 48M46 56L65 55M47 54L51 36',pine,4)
    + line('M10 90Q27 67 61 43','#c9e742',2.4)
    + line('M29 38Q37 28 53 26','#f7ffac',4)
    + spark(60,25,2.5);
  const meat = () =>
    path('M45 65L31 80C35 94 16 98 15 85C1 83 6 66 19 69L33 54Z',grad('#fffaf1','#fff','#ffdfaf'),warm)
    + path('M18 85Q23 91 27 80L38 66L38 73L29 81Q29 92 21 91Z','#e1ae79')
    + path('M24 65C23 47 30 23 49 13C66 4 84 12 90 28C98 48 81 70 52 74Q30 80 24 65Z',grad('#ffb745','#ff772e','#e34221','#bb2623'),warm)
    + path('M26 56Q29 70 47 66Q85 59 88 29C98 49 78 69 51 72Q26 78 26 56Z','#a42b244c')
    + path('M31 46Q34 28 54 20Q65 16 67 23Q66 27 57 28Q41 32 31 46Z','#ffcf6b')
    + line('M46 26Q51 21 58 21','#fff2a3',4)
    + spark(39,33,2.6)
    + dot(60,53,3,'#bc3620') + dot(72,48,2.4,'#bc3620') + dot(66,43,2,'#bc3620');
  const foot = () =>
    path('M11 17C15 12 23 25 25 21Q24 1 32 1Q40 2 39 21C43 23 51 11 56 16Q63 20 51 35C43 44 49 57 34 60C17 62 19 47 14 37Q3 24 11 17Z',blue(),ink,4.4)
    + path('M21 46Q30 57 44 44Q44 57 34 58Q24 59 21 46Z','#1f57b2')
    + line('M30 10L30 15M14 22L17 27M47 25L51 22','#e7ffff',3.4);
  switch (name) {
    case 'leaf': body=leaf(); break;
    case 'meat': body=meat(); break;
    case 'food':
      body=group('translate(30 49) rotate(-53) scale(.69) translate(-50 -50)',leaf())
        + group('translate(23 23) scale(.76)',meat());
      break;
    case 'game':
      body=path('M31 20Q39 20 44 24H56C72 14 84 21 88 37L94 64C98 83 82 90 71 78L60 66H40L29 78C16 91 2 81 6 64L12 37Q16 20 31 20Z',grad('#ab90ff','#8462f5','#5a43db','#3a339c'),berry)
        +path('M7 67Q13 81 25 71L38 59H62L75 71Q89 82 93 65Q95 85 81 81Q75 81 61 64H39Q22 84 14 81Q6 78 7 67Z','#3e2c9a')
        +line('M17 35Q23 20 37 26M63 26Q75 21 81 31','#d3c5ff',4)
        +path('M25 32H35V41H44V51H35V60H25V51H16V41H25Z',grad('#fff','#fff','#c7e3fa'),berry,3.3)
        +dot(66,51,7.4,grad('#fff56d','#ffb700'),berry,3)
        +dot(78,39,7.4,grad('#ffa291','#fe3e50'),berry,3)
        +spark(64,49,2.1)+spark(76,37,2.1)
        +line('M47 33H53','#42288b',4);
      break;
    case 'roar':
      body=path('M5 77Q15 64 9 45C3 15 26 7 45 18L62 20Q75 22 71 39L67 45L35 43L64 62Q69 66 63 73Q52 83 33 75L29 91Z',grad('#c7f766','#83d344','#2a9b59'),pine,4)
        +path('M29 42L68 43L51 55L63 65Q44 67 29 42Z','#a2353b',pine,2.4)
        +path('M35 43L40 50L44 43L49 51L54 43L59 51L64 44','#fff9da',pine,1.8)
        +path('M34 58Q43 69 61 67Q49 73 35 69Z','#fff295')
        +dot(28,30,8.9,white,pine,2.8)+dot(31,30,4.8,'#18343f')+spark(32,27,1.55)
        +dot(60,31,2.8,pine)+dot(19,55,3.2,pine)+dot(24,63,2.3,pine)
        +line('M78 36Q89 46 78 57M85 26Q105 46 86 67',ink,7.6)
        +line('M78 36Q89 46 78 57M85 26Q105 46 86 67','#49cefa',3.5);
      break;
    case 'ear':
      body=path('M42 91Q28 90 28 72C28 53 10 46 18 27C29-4 77 6 72 37Q71 50 59 62C50 73 60 91 42 91Z',grad('#fff0ac','#fdb069','#ee8155'),warm,4)
        +line('M31 38C30 16 60 17 59 37Q59 48 45 53Q36 56 42 67',warm,5)
        +line('M35 37Q47 37 43 47',warm,4)
        +line('M80 29Q91 40 80 51M87 20Q104 41 87 60',ink,6)
        +line('M80 29Q91 40 80 51M87 20Q104 41 87 60','#77dfff',2.8);
      break;
    case 'walk':
      body=group('translate(44 5) scale(.8) rotate(14 32 31)',foot())
        +group('translate(1 39) scale(.9) rotate(-15 32 31)',foot());
      break;
    case 'fact':
      body=path('M56 64L64 56L89 80L81 90Z',grad('#507a99','#f5ffff','#4980ae'),ink)
        +path('M62 73Q57 69 63 63Q69 57 73 61L92 79Q98 85 91 92Q85 99 78 92Z',red(),warm)
        +line('M72 67L88 82','#ffc192',4)
        +dot(39,39,33,grad('#8afbff','#1dbef1','#208cd1','#2867b3'),ink,4)
        +dot(39,39,24,grad('#6bddff','#a4edff','#f4ffff'),ink,3.2)
        +line('M22 40Q24 27 35 23','#fff',5)
        +spark(43,22,2.7)
        +line('M51 53L55 48','#fff',3.4);
      break;
    case 'home':
      body=path('M17 43L50 14L83 43V81Q83 91 73 91H27Q17 91 17 81Z',grad('#ffb348','#ffe68b','#ffcf58'),warm)
        +path('M19 45L49 20L81 42V59L50 35L19 60Z','#d67b2b')
        +path('M36 90V67C36 48 64 48 64 67V90Z',blue(),ink,3.8)
        +dot(56,73,3.2,'#fff3a1',ink,1.5)
        +path('M8 40L43 10Q50 4 57 10L92 40C100 48 90 59 82 52L50 26L18 52C10 59 0 48 8 40Z',red(),warm)
        +line('M15 41L46 15Q50 12 53 15L63 23','#ffd997',4)
        +line('M24 65V79','#fff3bf',4);
      break;
    case 'star':
      body=path('M43 11Q50-1 57 11L68 31L88 34Q100 36 91 47L76 63L79 85Q80 97 68 91L50 82L32 91Q20 97 21 85L24 63L9 47Q0 36 12 34L32 31Z',grad('#fffca8','#ffea40','#ffc116','#f78402'),'#a95415',4)
        +path('M24 78Q59 75 84 37L91 38Q95 40 89 46L74 62L77 86Q77 93 69 89L50 79L30 90Q22 94 23 84Z','#e66b0d55')
        +path('M14 41L34 37Q38 36 39 32L48 13Q50 9 52 16L46 40Q45 45 41 45L17 45Q11 44 14 41Z','#fffbd0')
        +spark(31,52,3.4);
      break;
    case 'sound':
    case 'mute':
      body=path('M11 33H25L44 16Q55 7 55 21V79Q55 93 44 84L25 67H11Q6 67 6 61V39Q6 33 11 33Z',blue(),ink)
        +path('M28 65L53 48V81Q53 87 47 83Z','#115dbb80')
        +line('M25 36V64',ink,3)
        +line('M14 42V54M34 38L46 27','#d6ffff',4);
      if(name==='sound'){
        const waves='M68 34Q80 50 68 66M81 22Q102 50 81 78';
        body+=line(waves,ink,10)+line(waves,'#18b6f8',4.8)
          +line('M81 22L84 27M68 34L70 37','#8ceaff',3);
      }else{
        const cross='M68 38L90 62M68 62L90 38';
        body+=line(cross,'#8e2530',13)+line(cross,'#ff474c',7.1)
          +line('M68 38L70 40M90 38L88 40','#ffb3a5',3.4);
      }
      break;
    case 'again':
      body=path('M11 16Q12 9 18 13L27 21C56-5 96 19 93 55C91 95 39 106 16 73C10 63 22 53 30 62C45 82 75 75 76 53C78 33 56 20 39 33L46 41Q52 48 43 49L13 51Q6 51 7 44Z',blue(),ink)
        +line('M16 23L14 39M40 21Q64 9 81 32','#dcffff',4)
        +spark(85,40,2.6);
      break;
    case 'next':
    case 'back':
      body=path('M42 13Q51 5 55 17L55 33H84Q94 33 94 43V57Q94 67 84 67H55V83Q52 95 42 87L8 57Q1 50 8 43Z',blue(),ink)
        +path('M10 50L43 77Q49 81 53 76V84Q50 91 43 84L9 55Z','#174db276')
        +line('M15 46L44 21M63 40H85','#ddffff',4);
      if(name==='next')body=group('translate(100 0) scale(-1 1)',body);
      break;
    case 'full': {
      const corners='M13 35V13H35M65 13H87V35M87 65V87H65M35 87H13V65';
      body=line(corners,'#104558',15)+line(corners,grad('#33bfb6','#168397','#116481'),8);
      break;
    }
    default: throw new Error('Нет иконки '+name);
  }
  return '<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%" viewBox="0 0 100 100" aria-hidden="true" focusable="false" stroke-linecap="round" stroke-linejoin="round"><defs>'+defs+'</defs>'+body+'</svg>';
}
