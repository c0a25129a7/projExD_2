import math
import os
import random
import sys
import time
import pygame as pg


WIDTH, HEIGHT = 1100, 650
DELTA = {
    pg.K_UP: (0, -5),
    pg.K_DOWN: (0, +5),
    pg.K_LEFT: (-5, 0),
    pg.K_RIGHT: (+5, 0),
}
os.chdir(os.path.dirname(os.path.abspath(__file__)))


def check_bound(obj_rct: pg.Rect) -> tuple[bool, bool]:
    """
    引数:こうかとんRectかばくだんRect
    戻り値:タプル（横方向判定結果，縦方向判定結果）
    画面内ならTrue，画面外ならFalse
    """
    yoko, tate = True, True
    if obj_rct.left < 0 or WIDTH < obj_rct.right:  # 横方向判定
        yoko = False
    if obj_rct.top < 0 or HEIGHT < obj_rct.bottom:  # 縦方向判定
        tate = False
    return yoko, tate

def gameover(screen: pg.Surface) -> None:  
    """
    ゲームオーバー時に，半透明の黒い画面上に「Game Over」と
    泣いているこうかとん画像を5秒間表示する
    引数:screen（画面Surface）
    戻り値:なし
    """
    # 1. 黒い矩形のSurfaceを作り透明度を設定
    black_img = pg.Surface((WIDTH, HEIGHT))
    pg.draw.rect(black_img, (0, 0, 0), (0, 0, WIDTH, HEIGHT))
    black_img.set_alpha(128)
    # 2. 「Game Over」のフォントSurfaceを作り配置
    fonto = pg.font.Font(None, 80)
    txt = fonto.render("Game Over", True, (255, 255, 255))
    txt_rct = txt.get_rect(center=(WIDTH // 2, HEIGHT // 2))
    black_img.blit(txt, txt_rct)
    # 3. 泣いているこうかとん画像を左右に配置
    cry_img = pg.transform.rotozoom(pg.image.load("fig/8.png"), 0, 0.9)
    cry_rct_l = cry_img.get_rect(center=(WIDTH // 2 - 200, HEIGHT // 2))
    cry_rct_r = cry_img.get_rect(center=(WIDTH // 2 + 200, HEIGHT // 2))
    black_img.blit(cry_img, cry_rct_l)
    black_img.blit(cry_img, cry_rct_r)
    # 4. screenに貼り付けて更新し5秒停止
    screen.blit(black_img, [0, 0])
    pg.display.update()
    time.sleep(5)

def init_bb_imgs() -> tuple[list[pg.Surface], list[int]]:  
    """
    サイズの異なる爆弾Surfaceのリストと加速度リストを生成する
    引数:なし
    戻り値:タプル（爆弾Surfaceリスト，加速度リスト）
    """
    bb_imgs = []
    for r in range(1, 11):
        bb_img = pg.Surface((20 * r, 20 * r))
        pg.draw.circle(bb_img, (255, 0, 0), (10 * r, 10 * r), 10 * r)
        bb_img.set_colorkey((0, 0, 0))
        bb_imgs.append(bb_img)
    bb_accs = [a for a in range(1, 11)]
    return bb_imgs, bb_accs

def get_kk_imgs() -> dict[tuple[int, int], pg.Surface]:  
    """
    移動量タプルと対応する回転・反転済みこうかとんSurfaceの辞書を返す
    引数:なし
    戻り値:辞書（キー:移動量タプル，値:こうかとんSurface）
    """
    kk_base = pg.image.load("fig/3.png")
    kk_flip = pg.transform.flip(kk_base, True, False)  # 右向き用反転画像
    kk_dict = {
        (0, 0): pg.transform.rotozoom(kk_base, 0, 0.9),      # 静止（左向き）
        (-5, 0): pg.transform.rotozoom(kk_base, 0, 0.9),     # 左
        (-5, -5): pg.transform.rotozoom(kk_base, -45, 0.9),  # 左上
        (0, -5): pg.transform.rotozoom(kk_flip, 90, 0.9),    # 上
        (+5, -5): pg.transform.rotozoom(kk_flip, 45, 0.9),   # 右上
        (+5, 0): pg.transform.rotozoom(kk_flip, 0, 0.9),     # 右
        (+5, +5): pg.transform.rotozoom(kk_flip, -45, 0.9),  # 右下
        (0, +5): pg.transform.rotozoom(kk_flip, -90, 0.9),   # 下
        (-5, +5): pg.transform.rotozoom(kk_base, 45, 0.9),   # 左下
    }
    return kk_dict

def calc_orientation(
    org: pg.Rect,
    dst: pg.Rect,
    current_xy: tuple[float, float],
) -> tuple[float, float]: 
    """
    orgから見てdstがある方向への正規化済み速度ベクトルを返す
    距離が300未満の場合は慣性としてcurrent_xyをそのまま返す
    引数:org（出発点Rect），dst（目標点Rect），current_xy（現在の速度タプル）
    戻り値:タプル（横方向速度，縦方向速度）
    """
    dx = dst.centerx - org.centerx
    dy = dst.centery - org.centery
    norm = math.hypot(dx, dy)
    if norm < 500:  # 慣性に切り替わる距離
        return current_xy
    scale = math.sqrt(18) / norm  # 追尾時の基本速度
    return dx * scale, dy * scale


def main():
    # 1. 画面・背景の初期化
    pg.display.set_caption("逃げろ！こうかとん")
    screen = pg.display.set_mode((WIDTH, HEIGHT))
    bg_img = pg.image.load("fig/pg_bg.jpg")  

    # 2. こうかとんの初期化
    kk_img = pg.transform.rotozoom(pg.image.load("fig/3.png"), 0, 0.9)
    kk_imgs = get_kk_imgs()  # 画像辞書を取得
    kk_img = kk_imgs[(0, 0)]
    kk_rct = kk_img.get_rect()
    kk_rct.center = 300, 200

    # 3. 爆弾の初期化
    bb_imgs, bb_accs = init_bb_imgs()  # リスト生成関数を呼び出し
    bb_img = bb_imgs[0]  # 初期爆弾Surface
    bb_img = pg.Surface((20, 20))  # 空のsurface
    pg.draw.circle(bb_img, (255, 0, 0), (10, 10), 10)  #赤い円の描画
    bb_img.set_colorkey((0, 0, 0))  # 黒い部分を透明化
    bb_rct = bb_img.get_rect()  # 爆弾Rectの取得
    bb_rct.centerx = random.randint(0, WIDTH)  # 爆弾の初期座標
    bb_rct.centery = random.randint(0, HEIGHT)  # 爆弾の初期座標
    vx, vy = +5, +5  # 爆弾の速度

    # 4. 時間管理の初期化
    clock = pg.time.Clock()
    tmr = 0

    while True:
        # イベント処理（終了判定）
        for event in pg.event.get():
            if event.type == pg.QUIT: 
                return

        # ゲームオーバー判定
        if kk_rct.colliderect(bb_rct):
            gameover(screen)
            return

        # 背景の描画
        screen.blit(bg_img, [0, 0]) 

        # こうかとんの移動量計算
        key_lst = pg.key.get_pressed()
        sum_mv = [0, 0]
        for key, mv in DELTA.items():
            if key_lst[key]:
                sum_mv[0] += mv[0]
                sum_mv[1] += mv[1]
        #if key_lst[pg.K_UP]:
         #   sum_mv[1] -= 5
        #if key_lst[pg.K_DOWN]:
        #    sum_mv[1] += 5
        #if key_lst[pg.K_LEFT]:
        #    sum_mv[0] -= 5
        #if key_lst[pg.K_RIGHT]:
        #   sum_mv[0] += 5

        # こうかとんの移動
        kk_rct.move_ip(sum_mv)
        if check_bound(kk_rct) != (True, True):
            kk_rct.move_ip(-sum_mv[0], -sum_mv[1])
        kk_img = kk_imgs[tuple(sum_mv)]
        screen.blit(kk_img, kk_rct)

        # 爆弾の追尾・拡大・加速度計算
        vx, vy = calc_orientation(bb_rct, kk_rct, (vx, vy))
        avx = vx * bb_accs[min(tmr // 500, 9)]  # 横方向加速度反映
        avy = vy * bb_accs[min(tmr // 500, 9)]  # 縦方向加速度反映
        bb_img = bb_imgs[min(tmr // 500, 9)]  # 時間経過で爆弾拡大
        bb_rct.width = bb_img.get_rect().width  # Rectの幅を更新
        bb_rct.height = bb_img.get_rect().height  # Rectの高さを更新

        # 爆弾の移動・壁反射・描画
        bb_rct.move_ip(avx, avy)  # vx, vy から avx, avy に変更
        bb_rct.move_ip(vx, vy)
        yoko, tate = check_bound(bb_rct)
        if not yoko:
            vx *= -1
        if not tate:
            vy *= -1
        screen.blit(bb_img, bb_rct)

        # 画面更新とフレームレート制御
        pg.display.update()
        tmr += 1
        clock.tick(50)


if __name__ == "__main__":
    pg.init()
    main()
    pg.quit()
    sys.exit()
