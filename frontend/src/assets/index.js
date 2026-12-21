/** Единый реестр медиа-файлов. Реальные файлы нужно положить по путям ниже. */
export { default as nearName } from './homePageImage/nearName.png';
export { default as coin } from './homePageImage/coin.png';
export { default as spins } from './homePageImage/spins.png';
export { default as tasks } from './homePageImage/tasks.png';
export { default as gift } from './homePageImage/gift.png';
export { default as book } from './homePageImage/book.png';
export { default as soundOn } from './homePageImage/soundOn.png';
export { default as soundOff } from './homePageImage/soundOff.png';

export { default as cherry } from './slot/cherry.png';
export { default as lemon } from './slot/lemon.png';
export { default as bell } from './slot/bell.png';
export { default as diamond } from './slot/diamond.png';
export { default as seven } from './slot/seven.png';

export { default as showPassword } from './authPage/showPassword.png';
export { default as hidePassword } from './authPage/hidePassword.png';
export { default as poorImage } from './giftsPageImage/poorImage.png';

export { default as stage20 } from './minigamePage/20_img.png';
export { default as stage40 } from './minigamePage/40_img.png';
export { default as stage60 } from './minigamePage/60_img.png';
export { default as stage80 } from './minigamePage/80_img.png';
export { default as stage100 } from './minigamePage/100_img.png';

const url = (path) => new URL(path, import.meta.url).href;

export const sounds = {
  mainMusic: url('./sounds/mainMusic.mp3'),
  mainSpin: url('./sounds/mainSpinMusic.mp3'),
  bigWin: [
    url('./sounds/big_win_sound1.mp3'),
    url('./sounds/big_win_sound2.mp3'),
    url('./sounds/big_win_sound3.mp3'),
    url('./sounds/big_win_sound4.mp3'),
  ],
  middleWin: [
    url('./sounds/middle_win_sound1.mp3'),
    url('./sounds/middle_win_sound2.mp3'),
    url('./sounds/middle_win_sound3.mp3'),
    url('./sounds/middle_win_sound4.mp3'),
  ],
  lessWin: [
    url('./sounds/less_win_sound1.mp3'),
    url('./sounds/less_win_sound2.mp3'),
    url('./sounds/less_win_sound3.mp3'),
    url('./sounds/less_win_sound4.mp3'),
  ],
  miniGameWin: url('./sounds/miniGameWin.mp3'),
  sendRequest: url('./sounds/sendReqMusic.mp3'),
  tap: url('./sounds/tap_sound.mp3'),
  paymentSuccess: url('./giftsPageSounds/paymentSuccess.mp3'),
  paymentReject: url('./giftsPageSounds/paymentReject.mp3'),
};
