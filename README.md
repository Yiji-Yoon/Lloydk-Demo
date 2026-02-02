
  전체 시스템 아키텍처

  graph TB
      subgraph "사용자"
          USER[브라우저]
      end

      subgraph "프론트엔드 (Port 5173)"
          VITE[Vite Dev Server/Nginx]
          HOME[Home.jsx<br/>데모 카탈로그]
          ONBOARDING[OnboardingService.jsx<br/>챗봇 메인 페이지]
          ANALYTICS[Analytics.jsx<br/>분석 대시보드]
          SIDEBAR[Sidebar.jsx<br/>Confluence 설정]
          CHAT[ChatArea.jsx<br/>채팅 인터페이스]
          API_CLIENT[API Client<br/>Axios]
      end

      subgraph "백엔드 (Port 8000)"
          ROOT[main.py<br/>root_app<br/>통합 라우터]

          subgraph "온보딩 모듈"
              ONB_MAIN[onboarding/main.py<br/>FastAPI App]
              CONFLUENCE_CLIENT[confluence_api.py<br/>Confluence API]
              PARSER[parser.py<br/>HTML 파싱]
              EMBEDDING_MGR[embedding.py<br/>임베딩 관리]
              CHATBOT[chatbot.py<br/>RAG 챗봇]
          end

          PROXY[Proxy<br/>/api/* → 192.168.123.41]
      end

      subgraph "외부 서비스"
          CONFLUENCE[Confluence<br/>문서 저장소]
          UPSTAGE[Upstage API<br/>LLM + Embedding]
          QDRANT[Qdrant<br/>Vector DB<br/>4096차원]
          BACKEND41[Backend 41<br/>기존 시스템]
      end

      USER --> VITE
      VITE --> HOME
      VITE --> ONBOARDING
      VITE --> ANALYTICS
      ONBOARDING --> SIDEBAR
      ONBOARDING --> CHAT

      HOME --> API_CLIENT
      ONBOARDING --> API_CLIENT
      ANALYTICS --> API_CLIENT

      API_CLIENT -->|/onboarding/*| ROOT
      API_CLIENT -->|/api/*| ROOT

      ROOT -->|mount| ONB_MAIN
      ROOT -->|proxy| PROXY

      ONB_MAIN --> CONFLUENCE_CLIENT
      ONB_MAIN --> EMBEDDING_MGR
      ONB_MAIN --> CHATBOT

      CONFLUENCE_CLIENT --> PARSER
      CONFLUENCE_CLIENT --> CONFLUENCE

      EMBEDDING_MGR --> UPSTAGE
      EMBEDDING_MGR --> QDRANT

      CHATBOT --> UPSTAGE
      CHATBOT --> QDRANT

      PROXY --> BACKEND41

      style USER fill:#e1f5ff
      style VITE fill:#61dafb
      style ROOT fill:#009688
      style ONB_MAIN fill:#009688
      style UPSTAGE fill:#ff6b6b
      style QDRANT fill:#4ecdc4
      style CONFLUENCE fill:#0052cc

  온보딩 서비스 상세 플로우

  sequenceDiagram
      participant U as 사용자
      participant F as Frontend
      participant B as Backend
      participant C as Confluence API
      participant P as Parser
      participant E as Embedding Manager
      participant Q as Qdrant
      participant UP as Upstage
      participant CB as Chatbot

      U->>F: 1. 온보딩 페이지 접속
      F->>B: GET /
      B-->>F: 헬스 체크 OK

      U->>F: 2. Confluence 연결 정보 입력
      F->>B: POST /onboarding/api/confluence/connect
      B->>C: Confluence 인증 및 Space 조회
      C-->>B: 페이지 목록
      B-->>F: 연결 성공

      F->>B: 3. POST /onboarding/api/confluence/categories
      B->>C: get_pages_dataframe()
      C-->>B: 모든 페이지 + 계층 구조
      B-->>F: level_1, level_2, level_3, level_4

      U->>F: 4. 문서 카테고리 선택
      F->>B: POST /onboarding/api/confluence/filter-pages
      B-->>F: 필터된 page_id 목록

      F->>B: 5. POST /onboarding/api/embedding/initialize
      B->>E: EmbeddingManager 생성
      E->>Q: 컬렉션 생성 (4096차원)
      B->>CB: ConfluenceChatbot 생성
      B-->>F: 초기화 완료

      F->>B: 6. POST /onboarding/api/embedding/embed-pages
      loop 각 페이지
          B->>C: get_page_content(page_id)
          C-->>B: HTML 콘텐츠
          B->>P: parse_storage_html()
          P-->>B: 정제된 텍스트
          B->>E: chunk_documents() (3000토큰)
          E->>UP: embedding_batch()
          UP-->>E: 벡터들
          E->>Q: upsert_documents()
      end
      B-->>F: 임베딩 완료

      U->>F: 7. 질문 입력
      F->>B: POST /onboarding/api/chat
      B->>CB: ask(query)
      CB->>UP: embedding(query)
      UP-->>CB: 질문 벡터
      CB->>Q: search_documents(top_k=3)
      Q-->>CB: 상위 3개 문서
      CB->>UP: LLM 호출 (solar-pro)
      UP-->>CB: 답변 생성
      CB-->>B: {"answer": "...", "sources": [...]}
      B-->>F: 답변 + 출처
      F-->>U: 메시지 표시

  디렉토리 구조

  Lloydk_Demo/
  │
  ├── docker-compose.yml          # 통합 배포 설정
  │
  ├── frontend/                   # React 프론트엔드
  │   ├── Dockerfile              # 멀티 스테이지 빌드
  │   ├── nginx.conf              # 프로덕션 서빙
  │   ├── package.json            # 의존성
  │   ├── vite.config.js          # Vite 설정
  │   │
  │   └── src/
  │       ├── pages/
  │       │   ├── Home.jsx                    # 데모 카탈로그 (6개 카드)
  │       │   ├── OnboardingService.jsx       # 온보딩 챗봇 메인
  │       │   └── Analytics.jsx               # 분석 대시보드
  │       │
  │       ├── components/
  │       │   ├── DemoCard.jsx                # 데모 카드 컴포넌트
  │       │   ├── PortalHeader.jsx            # 헤더
  │       │   ├── onboarding/
  │       │   │   ├── ChatArea.jsx            # 채팅 영역
  │       │   │   ├── Sidebar.jsx             # Confluence 설정
  │       │   │   ├── ChatHistory.jsx         # 세션 관리
  │       │   │   ├── MessageBubble.jsx       # 메시지 버블
  │       │   │   └── DocumentManager.jsx     # 문서 임베딩
  │       │   └── ui/                         # 40+ Radix UI 컴포넌트
  │       │
  │       └── api/
  │           ├── client.js                   # Axios 설정
  │           ├── entities.js                 # API 쿼리
  │           └── integrations.js             # 통합 API
  │
  └── backend/                    # FastAPI 백엔드
      ├── Dockerfile              # Python 3.9
      ├── requirements.txt        # 의존성
      ├── main.py                 # 통합 라우터 (마운팅 + 프록시)
      │
      └── onboarding/             # 온보딩 서비스 모듈
          ├── main.py             # FastAPI 앱 (엔드포인트)
          ├── .env                # 환경변수
          │
          └── app/
              ├── confluence_api.py       # Confluence REST API 클라이언트
              ├── parser.py               # HTML → 텍스트 변환
              ├── embedding.py            # Qdrant + Upstage 임베딩
              └── chatbot.py              # RAG 챗봇 (LangChain)

  핵심 기술 스택

  프론트엔드

  - React 18.2 + Vite 6.1 - 빠른 개발 & 빌드
  - TailwindCSS - 유틸리티 스타일링
  - Radix UI - 접근성 있는 헤드리스 컴포넌트
  - React Query - 서버 상태 관리
  - Axios - HTTP 클라이언트
  - Framer Motion - 애니메이션

  백엔드

  - FastAPI - 비동기 웹 프레임워크
  - LangChain - RAG 구현
  - Upstage API
    - solar-pro - 한국어 LLM
    - embeddings - 4096차원 벡터
  - Qdrant - 벡터 데이터베이스
  - Beautiful Soup - HTML 파싱
  - Pandas - 데이터 처리

  배포

  - Docker Compose - 컨테이너 오케스트레이션
  - Nginx - 프로덕션 웹 서버

  주요 API 엔드포인트
  ┌─────────────────────────────────────────┬────────┬─────────────────────────┐
  │               엔드포인트                │ 메서드 │          기능           │
  ├─────────────────────────────────────────┼────────┼─────────────────────────┤
  │ /onboarding/api/confluence/connect      │ POST   │ Confluence 연결         │
  ├─────────────────────────────────────────┼────────┼─────────────────────────┤
  │ /onboarding/api/confluence/categories   │ POST   │ 문서 계층 구조 조회     │
  ├─────────────────────────────────────────┼────────┼─────────────────────────┤
  │ /onboarding/api/confluence/filter-pages │ POST   │ 카테고리 필터링         │
  ├─────────────────────────────────────────┼────────┼─────────────────────────┤
  │ /onboarding/api/embedding/initialize    │ POST   │ Qdrant + Upstage 초기화 │
  ├─────────────────────────────────────────┼────────┼─────────────────────────┤
  │ /onboarding/api/embedding/embed-pages   │ POST   │ 문서 벡터화             │
  ├─────────────────────────────────────────┼────────┼─────────────────────────┤
  │ /onboarding/api/chat                    │ POST   │ 질문 → 답변 (일반)      │
  ├─────────────────────────────────────────┼────────┼─────────────────────────┤
  │ /onboarding/api/chat/stream             │ POST   │ 질문 → 답변 (스트리밍)  │
  ├─────────────────────────────────────────┼────────┼─────────────────────────┤
  │ /onboarding/api/collection/info         │ GET    │ Qdrant 컬렉션 통계      │
  ├─────────────────────────────────────────┼────────┼─────────────────────────┤
  │ /api/*                                  │ ALL    │ Backend 41로 프록시     │
  └─────────────────────────────────────────┴────────┴─────────────────────────┘
  데이터 흐름

  Confluence 문서
      ↓ (REST API)
  confluence_api.py - 페이지 수집
      ↓
  parser.py - HTML → 텍스트 변환
      ↓
  embedding.py - 청킹 (3000토큰, overlap 200)
      ↓
  Upstage API - 텍스트 → 벡터 (4096차원)
      ↓
  Qdrant - 벡터 저장 + 인덱싱
      ↓
  사용자 질문 입력
      ↓
  chatbot.py - RAG 실행
      ├─ 질문 벡터화 (Upstage)
      ├─ 유사 문서 검색 (Qdrant top 3)
      ├─ 프롬프트 구성 (LangChain)
      └─ 답변 생성 (Upstage solar-pro)
      ↓
  답변 + 출처 반환
