# Contentful CMA API Reference

Contentful Content Management API v1. Base URL:
```
https://api.contentful.com/spaces/{space_id}/environments/{env}
```
Upload API (binary assets):
```
https://upload.contentful.com/spaces/{space_id}
```

Auth: `Authorization: Bearer {access_token}` header on all requests.

## Endpoints

### Upload Binary
```
POST https://upload.contentful.com/spaces/{space_id}/uploads
Headers: Content-Type: application/octet-stream
Body: raw binary bytes
Response: {"sys": {"id": "<upload_id>"}}
```

### Create Asset
```
POST https://api.contentful.com/spaces/{space_id}/environments/{env}/assets
Headers: X-Contentful-Content-Type: blogPost (for entries) — not needed for assets
Body:
{
  "fields": {
    "title": {"en-US": "filename.jpg"},
    "description": {"en-US": "filename.jpg"},
    "file": {"en-US": {
      "contentType": "image/jpeg",
      "fileName": "filename.jpg",
      "uploadFrom": {"sys": {"type": "Link", "linkType": "Upload", "id": "<upload_id>"}}
    }}
  }
}
Response: {"sys": {"id": "<asset_id>", "version": 1}, ...}
```

### Update Asset (PUT with asset ID)
```
PUT https://api.contentful.com/spaces/{space_id}/environments/{env}/assets/{asset_id}
Headers: X-Contentful-Version: <version>
Body: same as create
```

### Process Asset
```
PUT https://api.contentful.com/spaces/{space_id}/environments/{env}/assets/{asset_id}/files/{locale}/process
Headers: X-Contentful-Version: <version>
```
Processing is async — poll the asset until `fields.file.{locale}.url` is present.

### Publish Asset
```
PUT https://api.contentful.com/spaces/{space_id}/environments/{env}/assets/{asset_id}/published
Headers: X-Contentful-Version: <version>
```

### Create Entry
```
POST https://api.contentful.com/spaces/{space_id}/environments/{env}/entries
Headers: X-Contentful-Content-Type: blogPost
Body:
{
  "fields": {
    "title": {"en-US": "My Post"},
    "slug": {"en-US": "my-post"},
    "content": {"en-US": <SlateDocument>},
    ...
  }
}
```

### Get Entry
```
GET https://api.contentful.com/spaces/{space_id}/environments/{env}/entries/{entry_id}
```

### Update Entry (set coverImage)
```
PUT https://api.contentful.com/spaces/{space_id}/environments/{env}/entries/{entry_id}
Headers: X-Contentful-Version: <version>
Body:
{
  "fields": {
    ...existing_fields...,
    "coverImage": {"en-US": {"sys": {"type": "Link", "linkType": "Asset", "id": "<asset_id>"}}}
  }
}
```

## Rate Limiting

Use `CALL_INTERVAL = 0.15` seconds between calls. The CMA API returns 429 on over-limit.

## Locale

All field values use `en-US`.

## Content Type ID

The Blog Post content type ID is `blogPost`.