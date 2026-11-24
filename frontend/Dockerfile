FROM node:22-alpine

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm ci || npm install

COPY . .

# rewrites resolve env at build time (routes-manifest.json)
ARG API_INTERNAL_URL=http://localhost:8001
ENV API_INTERNAL_URL=$API_INTERNAL_URL
RUN npm run build

EXPOSE 3000
CMD ["npm", "start"]
