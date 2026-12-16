-- GPU de Karl v2 : image 320 x 240 en 8 couleurs (BRAM), affichee en 640 x 480 a 60 Hz. Grille de 16 x 12 cases de C pixels.
-- Commande : forme x y l h couleur (4 bits chacun) ; l ou h = 0 vaut 16. cls efface, au debut du retour de trame pour ne pas scintiller.
-- Les formes (64 x 64 bits) sont etirees a la taille demandee, un pixel par cycle : src = floor(64 * i / taille). Les commandes attendent dans une file.
library ieee; use ieee.std_logic_1164.all; use ieee.numeric_std.all; use work.shape_pkg.all;
entity gpu is
  generic (C : positive := 20);
  port (clk : in std_logic; cls, v : in std_logic; cmd : in std_logic_vector(23 downto 0); rdy : out std_logic; idle : out std_logic;
        r, g, b : out std_logic_vector(3 downto 0); hs, vs : out std_logic);
end entity;
architecture rtl of gpu is
  constant W : positive := 16 * C; constant HT : positive := 12 * C; constant NPIX : positive := W * HT; constant Z : positive := 640 / W;
  subtype adr_t is unsigned(16 downto 0);
  type tab_t is array (0 to 15) of natural range 0 to 131071;
  function cells(i : natural) return positive is begin if i = 0 then return 16; else return i; end if; end function;
  function t_mul(k : natural) return tab_t is variable t : tab_t; begin for i in t'range loop t(i) := (i * k) mod 131072; end loop; return t; end function;
  function t_size return tab_t is variable t : tab_t; begin for i in t'range loop t(i) := cells(i) * C; end loop; return t; end function;
  function t_quo return tab_t is variable t : tab_t; begin for i in t'range loop t(i) := 64 / (cells(i) * C); end loop; return t; end function;
  function t_rem return tab_t is variable t : tab_t; begin for i in t'range loop t(i) := 64 mod (cells(i) * C); end loop; return t; end function;
  constant TX : tab_t := t_mul(C); constant TY : tab_t := t_mul(C * W); constant TYP : tab_t := t_mul(C); constant TS : tab_t := t_size; constant TQ : tab_t := t_quo; constant TR : tab_t := t_rem;
  type rom_t is array (0 to 32767) of std_logic;
  function init return rom_t is variable m : rom_t; begin for i in m'range loop m(i) := SHAPE_ROWS(i / 64)(i mod 64); end loop; return m; end function;
  signal rom : rom_t := init;
  type plane_t is array (0 to NPIX - 1) of std_logic; signal p0, p1, p2 : plane_t := (others => '0');
  type fifo_t is array (0 to 31) of std_logic_vector(24 downto 0); signal ff : fifo_t := (others => (others => '0')); signal wp, rp : unsigned(4 downto 0) := (others => '0'); signal full : std_logic := '0';
  type st_t is (G_IDLE, G_VB, G_FILL, G_SET, G_SET1, G_ROW, G_PIX); signal st : st_t := G_IDLE;
  signal o : std_logic_vector(24 downto 0) := (others => '0');
  signal s1 : unsigned(2 downto 0) := "000"; signal col : std_logic_vector(2 downto 0) := "000";
  signal wn, hn, wr, hr, ix, iy, ex, ey, px, py, px0 : unsigned(9 downto 0) := (others => '0'); signal wq, hq, u, vv : unsigned(5 downto 0) := (others => '0'); signal base, adr : adr_t := (others => '0');
  signal en0, en1, we, rb, vb, vbp : std_logic := '0'; signal ra : unsigned(14 downto 0) := (others => '0'); signal a0, a1, wa : adr_t := (others => '0'); signal wd : std_logic_vector(2 downto 0) := "000"; signal fill, f0, f1 : std_logic := '0';
  signal div : unsigned(1 downto 0) := "00"; signal pe : std_logic := '0'; signal hc, vc : unsigned(9 downto 0) := (others => '0'); signal line0, rd : adr_t := (others => '0'); signal q : std_logic_vector(2 downto 0) := "000"; signal h1, v1, d1 : std_logic := '0'; signal q1 : std_logic_vector(2 downto 0) := "000"; signal zx, zy : natural range 0 to Z - 1 := 0;
begin
  rdy <= not full; idle <= '1' when st = G_IDLE and wp = rp and full = '0' and en0 = '0' and en1 = '0' and we = '0' else '0';
  ------------------------------------------------------------ file de commandes et dessin
  process (clk)
    variable e : unsigned(10 downto 0); variable pop : std_logic;
  begin if rising_edge(clk) then
    if v = '1' and full = '0' then ff(to_integer(wp)) <= cls & cmd; wp <= wp + 1; end if;
    pop := '0'; en0 <= '0'; fill <= '0'; vbp <= vb;
    case st is
      when G_IDLE => o <= ff(to_integer(rp)); if wp /= rp or full = '1' then pop := '1'; rp <= rp + 1; st <= G_SET; end if;
      when G_SET =>                                                -- couleur, tailles, pas du balayage de la forme
        col <= o(2 downto 0); s1 <= unsigned(o(22 downto 20));
        wn <= to_unsigned(TS(to_integer(unsigned(o(11 downto 8)))), 10); wq <= to_unsigned(TQ(to_integer(unsigned(o(11 downto 8)))), 6); wr <= to_unsigned(TR(to_integer(unsigned(o(11 downto 8)))), 10);
        hn <= to_unsigned(TS(to_integer(unsigned(o(7 downto 4)))), 10); hq <= to_unsigned(TQ(to_integer(unsigned(o(7 downto 4)))), 6); hr <= to_unsigned(TR(to_integer(unsigned(o(7 downto 4)))), 10);
        px0 <= to_unsigned(TX(to_integer(unsigned(o(19 downto 16)))), 10); py <= to_unsigned(TYP(to_integer(unsigned(o(15 downto 12)))), 10); base <= to_unsigned(TY(to_integer(unsigned(o(15 downto 12)))), 17);
        iy <= (others => '0'); ey <= (others => '0'); vv <= (others => '0'); adr <= (others => '0'); st <= G_SET1; if o(24) = '1' then col <= "000"; st <= G_VB; end if;
      when G_VB => if vb = '1' and vbp = '0' then st <= G_FILL; end if;
      when G_FILL => en0 <= '1'; fill <= '1'; a0 <= adr; adr <= adr + 1; if adr = NPIX - 1 then st <= G_IDLE; end if;
      when G_SET1 => base <= base + px0; st <= G_ROW;
      when G_ROW => ix <= (others => '0'); ex <= (others => '0'); u <= (others => '0'); px <= px0; adr <= base; st <= G_PIX; if py >= HT then st <= G_IDLE; end if;
      when G_PIX =>
        if px < W then en0 <= '1'; end if; a0 <= adr; ra <= s1 & vv & u; adr <= adr + 1; px <= px + 1; ix <= ix + 1;
        e := ('0' & ex) + wr; if e >= wn then ex <= resize(e - wn, 10); u <= u + wq + 1; else ex <= e(9 downto 0); u <= u + wq; end if;
        if ix = wn - 1 then
          base <= base + W; py <= py + 1; iy <= iy + 1; st <= G_ROW; if iy = hn - 1 then st <= G_IDLE; end if;
          e := ('0' & ey) + hr; if e >= hn then ey <= resize(e - hn, 10); vv <= vv + hq + 1; else ey <= e(9 downto 0); vv <= vv + hq; end if;
        end if;
    end case;
    if v = '1' and full = '0' and pop = '0' and wp + 1 = rp then full <= '1'; elsif pop = '1' then full <= '0'; end if;
    -- lecture de la forme, puis ecriture si le bit est a 1
    en1 <= en0; a1 <= a0; f1 <= fill; rb <= rom(to_integer(ra));
    we <= en1 and (f1 or rb); wa <= a1; wd <= col;
  end if; end process;
  ------------------------------------------------------------ memoire d'image
  process (clk) begin if rising_edge(clk) then if we = '1' then p0(to_integer(wa)) <= wd(0); end if; q(0) <= p0(to_integer(rd)); end if; end process;
  process (clk) begin if rising_edge(clk) then if we = '1' then p1(to_integer(wa)) <= wd(1); end if; q(1) <= p1(to_integer(rd)); end if; end process;
  process (clk) begin if rising_edge(clk) then if we = '1' then p2(to_integer(wa)) <= wd(2); end if; q(2) <= p2(to_integer(rd)); end if; end process;
  ------------------------------------------------------------ balayage VGA : 1 pixel par 4 cycles
  process (clk)
    function bt(x : boolean) return std_logic is begin if x then return '1'; else return '0'; end if; end function;
  begin if rising_edge(clk) then
    div <= div + 1; pe <= '0'; if div = 3 then pe <= '1'; end if; vb <= bt(vc >= 480);
    if pe = '1' then
      if hc = 799 then hc <= (others => '0'); zx <= 0; rd <= line0;
        if vc = 524 then vc <= (others => '0'); line0 <= (others => '0'); rd <= (others => '0'); zy <= 0;
        else vc <= vc + 1; if vc < 479 then if zy = Z - 1 then zy <= 0; line0 <= line0 + W; rd <= line0 + W; else zy <= zy + 1; end if; end if; end if;
      else hc <= hc + 1; if hc < 639 then if zx = Z - 1 then zx <= 0; rd <= rd + 1; else zx <= zx + 1; end if; end if; end if;
      h1 <= bt(not (hc >= 656 and hc < 752)); v1 <= bt(not (vc >= 490 and vc < 492)); d1 <= bt(hc < 640 and vc < 480);     -- q est la valeur du pixel hc
      q1 <= q; hs <= h1; vs <= v1; r <= x"0"; g <= x"0"; b <= x"0";
      if d1 = '1' then r <= (others => q1(2)); g <= (others => q1(1)); b <= (others => q1(0)); end if;
    end if;
  end if; end process;
end architecture;
