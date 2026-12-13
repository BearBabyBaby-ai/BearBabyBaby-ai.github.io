/* 熊寶比價：各平台讀取規則（雲端程式 比價查詢.gs 每次查詢前讀取這個檔，修改後不用重新部署） */
var DIAG = {
  momo: function (q) { return 'https://m.momoshop.com.tw/search.momo?searchKeyword=' + encodeURIComponent(q); },
  Yahoo: function (q) { return 'https://tw.buy.yahoo.com/search/product?p=' + encodeURIComponent(q); },
  '蝦皮': function (q) { return 'https://shopee.tw/search?keyword=' + encodeURIComponent(q); },
  '博客來': function (q) { return 'https://search.books.com.tw/search/query/key/' + encodeURIComponent(q) + '/cat/all'; },
  '酷澎': function (q) { return 'https://www.tw.coupang.com/np/search?q=' + encodeURIComponent(q); }
};

var FETCHERS = {
  /* ---------- 露天（已實測） ---------- */
  '露天': function (q) {
    var s = JSON.parse(get_('https://rtapi.ruten.com.tw/api/search/v3/index.php/core/prod?q=' + encodeURIComponent(q) + '&type=direct&sort=rnk%2Fdc&limit=60&offset=1'));
    var ids = (s.Rows || []).map(function (r) { return r.Id; });
    if (!ids.length) return [];
    var d = JSON.parse(get_('https://rapi.ruten.com.tw/api/items/v2/list?gno=' + ids.join(',') + '&level=simple'));
    return (d.data || []).map(function (x) {
      return { name: x.name, price: x.goods_price, seller: x.user, sold: x.sold_num || 0,
        rating: null, ratingCount: null, sellerCredit: x.user_credit || 0,
        url: 'https://www.ruten.com.tw/item/show?' + x.id, img: (x.images && x.images.m_url && x.images.m_url[0]) || '' };
    });
  },

  /* ---------- PChome（已實測） ---------- */
  'PChome': function (q) {
    var d = JSON.parse(get_('https://ecshweb.pchome.com.tw/search/v3.3/all/results?q=' + encodeURIComponent(q) + '&page=1&sort=rnk/dc'));
    return (d.prods || []).map(function (p) {
      return { name: p.name, price: p.price, seller: 'PChome 24h', sold: null, rating: null, ratingCount: null,
        url: 'https://24h.pchome.com.tw/prod/' + p.Id, img: p.picS ? 'https://cs-a.ecimg.tw' + p.picS : '' };
    });
  },

  /* ---------- 蝦皮：有官方分潤金鑰用官方介面，沒有就讀搜尋資料 ---------- */
  '蝦皮': function (q) {
    var pr = PropertiesService.getScriptProperties();
    var app = pr.getProperty('SHOPEE_APP_ID'), sec = pr.getProperty('SHOPEE_SECRET');
    if (app && sec) {
      var body = JSON.stringify({ query: '{productOfferV2(keyword:' + JSON.stringify(q) + ',limit:50){nodes{itemId shopId productName priceMin priceMax ratingStar sales shopName offerLink productLink imageUrl}}}' });
      var ts = Math.floor(Date.now() / 1000);
      var sig = Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, app + ts + body + sec, Utilities.Charset.UTF_8)
        .map(function (b) { return ('0' + (b & 255).toString(16)).slice(-2); }).join('');
      var r = UrlFetchApp.fetch('https://open-api.affiliate.shopee.tw/graphql', { method: 'post', contentType: 'application/json', payload: body, muteHttpExceptions: true,
        headers: { Authorization: 'SHA256 Credential=' + app + ', Timestamp=' + ts + ', Signature=' + sig } });
      var j = JSON.parse(r.getContentText());
      if (j.errors) throw new Error(j.errors[0].message);
      return ((j.data && j.data.productOfferV2 && j.data.productOfferV2.nodes) || []).map(function (n) {
        return { name: n.productName, price: Number(n.priceMin), seller: n.shopName, sold: n.sales || 0,
          rating: n.ratingStar ? Number(n.ratingStar) : null, ratingCount: null,
          url: n.productLink || n.offerLink, img: n.imageUrl || '' };
      });
    }
    var d = JSON.parse(get_('https://shopee.tw/api/v4/search/search_items?by=relevancy&keyword=' + encodeURIComponent(q) + '&limit=60&newest=0&order=desc&page_type=search&scenario=PAGE_GLOBAL_SEARCH&version=2',
      { 'Referer': 'https://shopee.tw/search?keyword=' + encodeURIComponent(q), 'X-API-SOURCE': 'pc', 'X-Shopee-Language': 'zh-Hant' }));
    if (!d.items) throw new Error('蝦皮拒絕查詢' + (d.error ? '（' + d.error + '）' : ''));
    return d.items.map(function (it) {
      var b = it.item_basic || it;
      return { name: b.name, price: (b.price_min || b.price) / 100000, seller: b.shop_name || '', sold: b.historical_sold || b.sold || 0,
        rating: b.item_rating ? Math.round(b.item_rating.rating_star * 10) / 10 : null,
        ratingCount: b.item_rating && b.item_rating.rating_count ? b.item_rating.rating_count[0] : null,
        url: 'https://shopee.tw/product/' + b.shopid + '/' + b.itemid, img: b.image ? 'https://cf.shopee.tw/file/' + b.image + '_tn' : '' };
    });
  },

  /* ---------- momo ---------- */
  'momo': function (q) {
    var body = JSON.stringify({ host: 'momoshop', flag: 'searchEngine', data: { searchValue: q, searchType: '1', cateLevel: '-1', curPage: '1', priceS: '0', priceE: '9999999', isFuzzy: '0' } });
    var r = UrlFetchApp.fetch('https://apisearch.momoshop.com.tw/momoSearchCloud/moec/textSearch', { method: 'post', contentType: 'application/json', payload: body, muteHttpExceptions: true,
      headers: { 'User-Agent': UA, 'Origin': 'https://www.momoshop.com.tw', 'Referer': 'https://www.momoshop.com.tw/' } });
    var out = [];
    if (r.getResponseCode() < 400) {
      try {
        var j = JSON.parse(r.getContentText());
        var list = (j.rtnSearchData && j.rtnSearchData.goodsInfoList) || [];
        list.forEach(function (g) {
          out.push({ name: unesc_(g.goodsName), price: num_(g.SALE_PRICE || g.goodsPrice), seller: 'momo', sold: num_(g.totalSalesInfo && g.totalSalesInfo.text) || null,
            rating: g.goodsRating ? Number(g.goodsRating) : null, ratingCount: g.goodsReviewCount ? num_(g.goodsReviewCount) : null,
            url: 'https://www.momoshop.com.tw/goods/GoodsDetail.jsp?i_code=' + g.goodsCode, img: g.imgUrl || '' });
        });
      } catch (e) {}
    }
    if (out.length) return out;
    var html = get_('https://m.momoshop.com.tw/search.momo?searchKeyword=' + encodeURIComponent(q) + '&searchType=1&cateLevel=-1&ent=k&_isFuzzy=0');
    var seen = {}, m;
    var re = /i_code=(\d+)[\s\S]{0,1500}?class="prdName"[^>]*>([\s\S]*?)<[\s\S]{0,800}?class="price"[^>]*>([\s\S]*?)<\/b>/g;
    while ((m = re.exec(html)) && out.length < 60) {
      if (seen[m[1]]) continue; seen[m[1]] = 1;
      out.push({ name: unesc_(m[2]), price: num_(unesc_(m[3])), seller: 'momo', sold: null, rating: null, ratingCount: null,
        url: 'https://www.momoshop.com.tw/goods/GoodsDetail.jsp?i_code=' + m[1], img: '' });
    }
    if (!out.length) throw new Error('momo 沒有回傳商品資料（介面 HTTP ' + r.getResponseCode() + '）');
    return out;
  },

  /* ---------- Yahoo 購物中心 ---------- */
  'Yahoo': function (q) {
    var html = get_('https://tw.buy.yahoo.com/search/product?p=' + encodeURIComponent(q));
    var out = [], seen = {};
    var re = /href="(https:\/\/tw\.buy\.yahoo\.com\/gdsale\/[^"]*?(\d{6,})\.html)"[\s\S]{0,2500}?<span[^>]*>([^<]{4,200})<\/span>[\s\S]{0,1200}?\$\s?([\d,]+)/g, m;
    while ((m = re.exec(html)) && out.length < 60) {
      if (seen[m[2]]) continue; seen[m[2]] = 1;
      out.push({ name: unesc_(m[3]), price: num_(m[4]), seller: 'Yahoo 購物中心', sold: null, rating: null, ratingCount: null, url: m[1], img: '' });
    }
    if (!out.length) {
      var re2 = /"(?:ecTitle|title|name)"\s*:\s*"([^"]{6,200})"[^{}]{0,600}?"(?:price|currentPrice|finalPrice|salePrice)"\s*:\s*"?([\d,]+)[^{}]{0,600}?"(?:url|link|ecUrl)"\s*:\s*"([^"]*gdsale[^"]*?(\d{6,})\.html[^"]*)"/g;
      while ((m = re2.exec(html)) && out.length < 60) {
        if (seen[m[4]]) continue; seen[m[4]] = 1;
        out.push({ name: unesc_(m[1].replace(/\\u([0-9a-f]{4})/gi, function (a, h) { return String.fromCharCode(parseInt(h, 16)); })), price: num_(m[2]), seller: 'Yahoo 購物中心', sold: null, rating: null, ratingCount: null,
          url: m[3].replace(/\\\//g, '/'), img: '' });
      }
    }
    return out;
  },

  /* ---------- 博客來 ---------- */
  '博客來': function (q) {
    var html = get_('https://search.books.com.tw/search/query/key/' + encodeURIComponent(q) + '/cat/all');
    var out = [], seen = {};
    var re = /href="(?:https?:)?\/\/www\.books\.com\.tw\/products\/([A-Z0-9]+)[^"]*"[^>]*title="([^"]+)"[\s\S]{0,3000}?<b>(\d+)<\/b>\s*折?\s*(?:<b>(\d+)<\/b>)?\s*元/g, m;
    while ((m = re.exec(html)) && out.length < 60) {
      if (seen[m[1]]) continue; seen[m[1]] = 1;
      var price = m[4] ? Number(m[4]) : Number(m[3]);
      out.push({ name: unesc_(m[2]), price: price, seller: '博客來', sold: null, rating: null, ratingCount: null,
        url: 'https://www.books.com.tw/products/' + m[1], img: '' });
    }
    return out;
  },

  /* ---------- 酷澎 ---------- */
  '酷澎': function (q) {
    var html = get_('https://www.tw.coupang.com/np/search?q=' + encodeURIComponent(q) + '&listSize=60');
    var out = [], seen = {};
    var re = /href="(\/products\/[^"?]*?-(\d+)(?:\?[^"]*)?)"[\s\S]{0,4000}?class="name"[^>]*>([\s\S]*?)<\/div>[\s\S]{0,2000}?class="price-value"[^>]*>([\d,]+)<[\s\S]{0,1500}?(?:class="rating"[^>]*>([\d.]+)<[\s\S]{0,300}?class="rating-total-count"[^>]*>\(?([\d,]+)\)?)?/g, m;
    while ((m = re.exec(html)) && out.length < 60) {
      if (seen[m[2]]) continue; seen[m[2]] = 1;
      out.push({ name: unesc_(m[3]), price: num_(m[4]), seller: '酷澎', sold: null,
        rating: m[5] ? Number(m[5]) : null, ratingCount: m[6] ? num_(m[6]) : null,
        url: 'https://www.tw.coupang.com' + m[1].replace(/&amp;/g, '&'), img: '' });
    }
    if (!out.length && html.indexOf('/products/') < 0) throw new Error('酷澎 沒有回傳商品資料');
    return out;
  }
};

