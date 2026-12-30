(function(){
  function getCookie(name){
    var match = document.cookie.match(new RegExp('(^| )'+name+'=([^;]+)'));
    if(match) return decodeURIComponent(match[2]);
    return null;
  }
  function setCookie(name, value, days){
    var expires = '';
    if(days){
      var d = new Date(); d.setTime(d.getTime() + (days*24*60*60*1000));
      expires = '; expires=' + d.toUTCString();
    }
    document.cookie = name + '=' + encodeURIComponent(value) + expires + '; path=/';
  }
  function applyPref(){
    var v = getCookie('show_decor');
    if(v === '0'){
      document.body.classList.add('no-decor');
    } else {
      document.body.classList.remove('no-decor');
    }
  }
  document.addEventListener('DOMContentLoaded', function(){
    applyPref();
    var btn = document.getElementById('decorToggleBtn');
    if(!btn) return;
    function updateBtn(){ btn.textContent = document.body.classList.contains('no-decor') ? 'Show decor' : 'Hide decor'; }
    btn.addEventListener('click', function(e){
      e.preventDefault();
      if(document.body.classList.contains('no-decor')){
        setCookie('show_decor','1',365);
      } else {
        setCookie('show_decor','0',365);
      }
      applyPref();
      updateBtn();
    });
    updateBtn();
  });
})();
