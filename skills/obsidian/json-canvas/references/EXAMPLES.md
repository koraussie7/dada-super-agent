# Canvas Examples

## Mind Map

```json
{
  "nodes": [
    {
      "id": "c4a9e1f0d2b35678",
      "type": "text",
      "x": 400, "y": 50,
      "width": 300, "height": 100,
      "text": "# Central Idea"
    },
    {
      "id": "f1b2c3d4e5a67890",
      "type": "text",
      "x": 100, "y": 300,
      "width": 250, "height": 80,
      "text": "## Branch 1"
    },
    {
      "id": "a2b3c4d5e6f78901",
      "type": "text",
      "x": 450, "y": 300,
      "width": 250, "height": 80,
      "text": "## Branch 2"
    },
    {
      "id": "b3c4d5e6f7a89012",
      "type": "text",
      "x": 800, "y": 300,
      "width": 250, "height": 80,
      "text": "## Branch 3"
    }
  ],
  "edges": [
    {
      "id": "e1f0d2b3c4a56789",
      "fromNode": "c4a9e1f0d2b35678",
      "fromSide": "bottom",
      "toNode": "f1b2c3d4e5a67890",
      "toSide": "top",
      "toEnd": "arrow"
    },
    {
      "id": "e2f0d2b3c4a56789",
      "fromNode": "c4a9e1f0d2b35678",
      "fromSide": "bottom",
      "toNode": "a2b3c4d5e6f78901",
      "toSide": "top",
      "toEnd": "arrow"
    },
    {
      "id": "e3f0d2b3c4a56789",
      "fromNode": "c4a9e1f0d2b35678",
      "fromSide": "bottom",
      "toNode": "b3c4d5e6f7a89012",
      "toSide": "top",
      "toEnd": "arrow"
    }
  ]
}
```

## Project Board

```json
{
  "nodes": [
    {
      "id": "g1a9e1f0d2b35678",
      "type": "group",
      "x": 0, "y": 0,
      "width": 350, "height": 500,
      "label": "To Do",
      "color": "3"
    },
    {
      "id": "g2a9e1f0d2b35678",
      "type": "group",
      "x": 400, "y": 0,
      "width": 350, "height": 500,
      "label": "In Progress",
      "color": "5"
    },
    {
      "id": "g3a9e1f0d2b35678",
      "type": "group",
      "x": 800, "y": 0,
      "width": 350, "height": 500,
      "label": "Done",
      "color": "4"
    },
    {
      "id": "t1a9e1f0d2b35678",
      "type": "text",
      "x": 20, "y": 60,
      "width": 310, "height": 80,
      "text": "- [ ] Write spec\n- [ ] Design mockup\n- [ ] Research APIs"
    },
    {
      "id": "t2a9e1f0d2b35678",
      "type": "text",
      "x": 420, "y": 60,
      "width": 310, "height": 80,
      "text": "- [ ] Implement backend\n- [ ] Build frontend\n- [ ] Write tests"
    },
    {
      "id": "t3a9e1f0d2b35678",
      "type": "text",
      "x": 820, "y": 60,
      "width": 310, "height": 80,
      "text": "- [x] Setup project\n- [x] Requirements"
    }
  ],
  "edges": []
}
```