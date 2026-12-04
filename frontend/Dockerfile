FROM node:22-alpine

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm ci || npm install

ARG UI_BUILD_REV=1
RUN echo "$UI_BUILD_REV" > /tmp/ui-build-rev

COPY . .

# rewrites resolve env at build time (routes-manifest.json)
ARG API_INTERNAL_URL=http://localhost:8001
ENV API_INTERNAL_URL=$API_INTERNAL_URL
RUN npm run build

EXPOSE 3000
CMD ["npm", "start"]
