// Site-wide settings (ported from the Jekyll _config.yml).
export const SITE = {
  title: 'Minjae Isaac Kwon',
  description: 'Personal Website',
  url: 'https://isaack.dev',
  locale: 'ko_KR',
  lang: 'ko',
  titleSeparator: '-',
  gaId: 'G-894XVHGPT3',
};

export const AUTHOR = {
  name: 'Minjae Isaac Kwon',
  avatar: '/assets/img/profile_sq.jpg',
  bio: 'Physicist, Engineer, Mechanics',
  location: 'Turin, Italy',
  links: [
    { label: 'Email (Work)', url: 'mailto:isaac@uos.ac.kr' },
    { label: 'Website', url: 'https://isaack.dev' },
    { label: 'Facebook', url: 'https://facebook.com/Minjae.Isaac.Kwon' },
    { label: 'GitHub', url: 'https://github.com/Isaac-Kwon' },
  ],
};

export const NAV = [
  { title: 'About', url: '/about/' },
  { title: 'Posts', url: '/posts/' },
  { title: 'Projects', url: '/projects/' },
  { title: 'GPLAB', url: '/gplab/' },
] as const;

// Services listed on the landing page, in display order.
export const SERVICES = [
  {
    name: 'LabelLoom',
    url: 'https://isaack.dev/LabelLoom/',
    text: '라벨, 이름표, 바코드를 브라우저에서 디자인하고 스프레드시트로 한꺼번에 인쇄',
  },
  {
    name: 'Flagmark',
    url: 'https://flagmark.isaack.dev/',
    text: 'PDF를 읽으며 줄 번호와 함께 인용하고, 검토 의견을 Markdown으로 정리',
  },
  {
    name: 'Copperlint',
    url: 'https://isaack.dev/copperlint/',
    text: 'KiCad PCB의 부품 배치 규칙을 자동으로 검사',
  },
  {
    name: 'Lawlean',
    url: 'https://lawlean.isaack.dev/',
    text: '한국 법령을 참조 그래프로 분석하고 Lean 4 코드로 형식화',
  },
];
