// These illustrations can appear several times on the same screen.
function parkIcon(k) {
  const prefix = 'park-art-' + (parkIcon.serial = 1 + (parkIcon.serial || 0)) + '-';
  let count = 0, defs = '', body = '';
  const gradient = (type, attrs, colors) => {
    const id = prefix + (++count);
    defs += '<'+type+'Gradient id="'+id+'" '+attrs+'>'
      + colors.map((color,index) => '<stop offset="'+index/(colors.length-1)+'" stop-color="'+color+'"/>').join('')
      + '</'+type+'Gradient>';
    return 'url(#'+id+')';
  };
  const shade = (...colors) => gradient('linear', 'x1=".35" y1="0" x2=".58" y2="1"', colors);
  const curve = (...colors) => gradient('radial', 'cx=".32" cy=".23" r=".81"', colors);
  const path = (d,fill,stroke='none',w=4) =>
    '<path d="'+d+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+w+'"/>';
  const line = (d,stroke,w) => path(d,'none',stroke,w);
  const dot = (x,y,r,fill,stroke='none',w=3) =>
    '<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+w+'"/>';
  const group = (transform,s) => '<g transform="'+transform+'">'+s+'</g>';
  const glint = (x,y,size,color) => group('translate('+x+' '+y+') scale('+size+')',
    path('M0-9Q1-1 7 0Q1 1 0 9Q-1 1-7 0Q-1-1 0-9Z',color));
  const chestnut = '#803818', bark='#693512', pine='#115840', teal='#10445a';
  switch(k) {
    case 'adventure': {
      const paper='M13 38L36 27L64 36L83 28Q88 26 89 33L96 77Q97 80 93 82L67 94L35 84L10 92Q4 94 5 86L10 44Q10 40 13 38Z';
      body=path(paper,shade('#fffef5','#fff2b2','#ffd268'),bark)
        +path('M36 29L64 38L67 92L35 82Z',shade('#f6ce6d','#ffdb80','#ffecab'))
        +path('M10 62Q19 55 27 60Q35 65 36 73L36 82L8 90Z','#acdd61')
        +path('M65 69Q76 76 91 54L94 79L69 91Z','#65d2c1')
        +line('M37 30L35 82M64 39L67 91','#bf853e',2.7)
        +line('M15 43L34 34M71 42L84 36M69 86L89 77','#fffbed',3.4)
        +path(paper,'none',bark)
        +line('M23 41L23 58',bark,6)
        +path('M22 17Q25 12 28 17L39 34L33 33L43 47Q27 54 7 49L15 37L10 38Z',shade('#d4ff60','#7dd835','#20ab58'),pine,3.6)
        +line('M24 23L20 30M19 39L15 44','#f2ffa6',3.4)
        +'<path d="M21 74Q24 62 37 63C47 66 49 83 59 72Q65 65 63 54" fill="none" stroke="#a34123" stroke-width="5.2" stroke-dasharray="4 8"/>'
        +dot(21,74,5.5,'#ff6950',chestnut,3)
        +dot(63,55,6,'#ed5142',chestnut,3)
        +line('M60 12L63 54',bark,6.5)
        +line('M60 13L63 52','#ffbd51',2.4)
        +path('M61 11C73 1 82 17 95 11L90 24L96 35C82 43 74 27 62 37Z',shade('#ff9561','#ff5043','#e6243b'),'#902126',3.6)
        +line('M67 15C74 12 79 20 86 18','#ffcf9e',3.6)
        +dot(60,10,4.4,'#ffe037',bark,2.8);
      break;
    }
    case 'parade': {
      const frame='M18 13H82Q94 13 94 25V75Q94 87 82 87H18Q6 87 6 75V25Q6 13 18 13Z';
      const play='M36 35Q36 27 44 31L71 46Q77 50 71 54L44 69Q36 73 36 65Z';
      body=group('rotate(-5 50 50)',
        path(frame,shade('#237493','#184d63','#123c52'),'#0e3547',4)
        +'<path d="M17 21H83M17 79H83" fill="none" stroke="#f5fffe" stroke-width="6" stroke-dasharray="4 11.5"/>'
        +path('M8 27H92V73H8Z',shade('#70e754','#1bb574','#0e865c'),teal,2.6)
        +path('M10 29H90Q65 48 10 54Z','#a8f57b77')
        +line('M14 33H26','#ccff9f',3.5)
        +dot(50,50,31,shade('#e0fc8f','#73ec57','#19b665','#098565'),pine,4.2)
        +path('M23 52Q30 72 52 72Q69 70 79 48Q78 77 51 79Q25 78 23 52Z','#00785d77')
        +line('M28 40Q33 28 48 26','#f2ffd3',4)
        +dot(56,27,2.2,'#f2ffd3')
        +path(play,shade('#fff','#fffef2','#fff3ae'),pine,3.5));
      break;
    }
    case 'egg': {
      const egg='M50 7C67 7 80 34 80 52C80 71 66 81 50 81C34 81 20 71 20 52C20 34 33 7 50 7Z';
      const spot=shade('#ec8620','#b94f13');
      const twig=shade('#ffd363','#f6a236','#b45a1a');
      const leaf=shade('#dafa50','#8ed939','#26a054');
      body=path('M12 71C8 54 23 52 41 55Q64 47 84 57Q92 60 88 72L84 81L14 78Z',shade('#e69833','#84441a','#632e13'),bark,3.4)
        +path('M25 71Q7 70 5 46Q24 46 28 63Z',leaf,pine,2.5)
        +line('M12 54L24 67',pine,2)
        +path('M73 66Q74 45 94 43Q94 61 73 66Z',leaf,pine,2.5)
        +line('M87 51L76 63',pine,2)
        +path(egg,curve('#fffbd2','#ffe75b','#ffbf20','#e87515'),chestnut,3.5)
        +path('M23 56C28 64 39 70 53 66Q71 60 77 40C81 58 73 76 54 77Q28 79 23 56Z','#bc531b3b')
        +path('M53 12Q62 14 66 23Q63 29 55 26Q49 23 53 12Z',spot)
        +path('M30 44C34 38 44 39 46 48C48 57 39 62 33 58Q24 53 30 44Z',spot)
        +path('M62 38Q68 32 74 39Q78 51 67 51C59 51 57 43 62 38Z',spot)
        +dot(52,34,3.6,spot)+dot(56,58,4.7,spot)+dot(42,64,2.1,'#d56913')
        +path('M29 32C32 22 39 14 45 14Q50 16 43 21Q36 27 34 33Q29 36 29 32Z','#fffef4')
        +dot(28,39,2.5,'#fffde0')
        +path('M7 62Q35 70 52 68Q69 71 90 58Q96 57 94 67L90 73Q94 78 85 82C80 94 61 94 47 94Q20 93 15 85Q8 84 11 76Q1 63 7 62Z',shade('#ffc452','#ef8a22','#b75517'),bark,3.4)
        +path('M15 77Q41 89 74 80Q58 96 27 88Z','#9c4319')
        +path('M13 82Q39 83 65 71L90 60Q94 66 88 71Q67 86 38 89Q16 90 13 82Z',twig,bark,2.6)
        +path('M7 63Q37 72 61 67Q65 73 56 75Q29 82 11 72Z',twig,bark,2.8)
        +line('M16 68Q24 71 35 71M40 85Q58 82 69 76','#ffe07a',2.5)
        +path('M57 92Q74 88 83 73Q93 70 89 79Q82 91 57 92Z',twig,bark,2.5)
        +path('M26 88Q8 91 5 78Q20 74 26 88Z',leaf,pine,2.4)
        +glint(16,27,1.1,'#fff6ae')+glint(85,21,.92,'#fff498');
      break;
    }
    case 'sticker': {
      const red=shade('#b42937','#ff4345','#ff8564');
      const track='M28 31C31 22 42 35 43 32C43 13 57 12 57 32C59 35 69 22 72 31C75 39 64 44 63 51C62 64 38 64 37 51C36 44 25 39 28 31Z';
      body=path('M27 52L52 62L37 94L27 81L11 84Z',red,'#7c2130',4)
        +path('M73 52L48 62L63 94L73 81L89 84Z',red,'#7c2130',4)
        +line('M24 68L20 77M76 68L80 77','#ffcc83',4)
        +dot(50,39,35,shade('#fff7a6','#ffe337','#ffb522','#ed7e0b'),chestnut,4)
        +dot(50,39,28,curve('#fff99b','#ffe13b','#ffbf18'),'#c37816',2.7)
        +line('M23 26Q30 12 46 9','#fffce7',4)
        +path(track,shade('#b95120','#7c320d'),'#7e340e',2.2)
        +line('M48 27L49 23M34 34L38 38','#ffb24f',3)
        +glint(76,20,1.16,'#fffde6');
      break;
    }
    default: throw new Error('Нет иконки '+k);
  }
  return '<svg xmlns="http://www.w3.org/2000/svg" width="100%" height="100%" viewBox="0 0 100 100" aria-hidden="true" focusable="false" stroke-linecap="round" stroke-linejoin="round"><defs>'+defs+'</defs>'+body+'</svg>';
}
