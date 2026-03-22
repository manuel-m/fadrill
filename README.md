# FRADRILL


## How to dev

Check `Makefile` 

## Tech Stack 

* uv
* FastAPI
* MongoDB
* pnpm
* React
* tanstack query, tanstack router
* Tailwind CSS
* React
* Docker
* MQTT
* Playwright
* InfluxDB


## Mongo

```
use training
db.createCollection("tasks")
db.tasks.insertOne({ title: "Learn MongoDB", priority: 1, completed: false })
db.tasks.insertMany([
  { title: "Build API", priority: 2, completed: false },
  { title: "Write tests", priority: 3, completed: true }
])

db.tasks.find()
db.tasks.find({ priority: { $lte: 2 } })
db.tasks.findOne({ completed: true })
```

## React 

[React TypeScript Cheatsheet](https://react-typescript-cheatsheet.netlify.app/docs/basic/getting-started/basic_type_example)