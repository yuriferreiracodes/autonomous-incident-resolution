FROM node:22-slim

WORKDIR /code

# Dependencies first: this layer is cached until they change
COPY package.json package-lock.json ./
RUN npm ci

COPY . .

CMD ["npm", "run", "dev"]
