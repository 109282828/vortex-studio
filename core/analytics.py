class Analytics:
    def __init__(self):
        self.data = []

    def add(self, video, views, likes, comments, reposts):
        self.data.append({
            "video": video, "views": views, "likes": likes,
            "comments": comments, "reposts": reposts
        })

    def list(self):
        return self.data

    def summary(self):
        if not self.data:
            return {}
        return {
            "count": len(self.data),
            "total_views": sum(x["views"] for x in self.data),
            "total_likes": sum(x["likes"] for x in self.data),
        }
