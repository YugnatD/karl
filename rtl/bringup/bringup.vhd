-- Mise en route Basys 3 : etoile VGA, UART RX/TX, LED, JEDEC ID de la flash via STARTUPE2.
library ieee;
use ieee.std_logic_1164.all;
use ieee.numeric_std.all;

entity bringup is
  port (
    clk       : in    std_logic;
    uart_rx   : in    std_logic;
    uart_tx   : out   std_logic;
    led       : out   std_logic_vector(15 downto 0);
    vga_r, vga_g, vga_b : out std_logic_vector(3 downto 0);
    vga_hs, vga_vs      : out std_logic;
    qspi_cs_n : out   std_logic;
    qspi_dq   : inout std_logic_vector(3 downto 0));
end entity;

architecture rtl of bringup is
  component STARTUPE2 is
    generic (PROG_USR : string := "FALSE"; SIM_CCLK_FREQ : real := 0.0);
    port (CFGCLK, CFGMCLK, EOS, PREQ : out std_logic;
          CLK, GSR, GTS, KEYCLEARB, PACK, USRCCLKO, USRCCLKTS, USRDONEO, USRDONETS : in std_logic);
  end component;

  component IOBUF is
    port (I, T : in std_logic; O : out std_logic; IO : inout std_logic);
  end component;

  constant BAUD_DIV : natural := 868;  -- 100 MHz / 115200

  -- VGA 640x480, pixel a 25 MHz (clock enable)
  signal div : unsigned(1 downto 0) := "00";
  signal pe  : std_logic := '0';
  signal hc, vc : unsigned(9 downto 0) := (others => '0');
  type prod_t is array (0 to 4) of signed(19 downto 0);
  signal pa, pb, ps : prod_t := (others => (others => '0'));
  signal hit : std_logic_vector(4 downto 0) := (others => '0');
  signal hs_d, vs_d, de_d : std_logic_vector(3 downto 0) := (others => '0');
  type coef_t is array (0 to 4) of integer;
  constant NX : coef_t := (0, 243, -243, -150, 150);
  constant NY : coef_t := (-256, -79, -79, 207, 207);

  -- Flash
  signal sck, cs_n, mosi : std_logic := '1';
  signal dq_o, dq_i, dq_t : std_logic_vector(3 downto 0);
  signal fcnt : unsigned(26 downto 0) := (others => '0');
  signal id, id_sh : std_logic_vector(23 downto 0) := (others => '0');

  -- UART
  signal rx_s : std_logic_vector(2 downto 0) := "111";
  signal rx_cnt : natural range 0 to 2 * BAUD_DIV := 0;
  signal rx_bit : natural range 0 to 9 := 0;
  signal rx_busy : std_logic := '0';
  signal rx_sh, rx_byte : std_logic_vector(7 downto 0) := (others => '0');
  signal tx_sh : std_logic_vector(9 downto 0) := (others => '1');
  signal tx_cnt : natural range 0 to BAUD_DIV - 1 := 0;
  signal tx_bit : natural range 0 to 10 := 0;
  constant MSG : string := "KARL FLASH=###### RX=##" & CR & LF;
  signal msg_i : natural range 0 to MSG'length := 0;

  function hex(n : std_logic_vector(3 downto 0)) return std_logic_vector is
    variable u : unsigned(7 downto 0) := resize(unsigned(n), 8);
  begin
    if u < 10 then return std_logic_vector(u + 48); else return std_logic_vector(u + 55); end if;
  end function;
begin
  ---------------------------------------------------------------- VGA
  process (clk)
    variable x, y : signed(10 downto 0);
    variable n : natural range 0 to 5;
  begin
    if rising_edge(clk) then
      div <= div + 1;
      pe  <= '0';
      if div = 3 then pe <= '1'; end if;
      if pe = '1' then
        if hc = 799 then
          hc <= (others => '0');
          if vc = 524 then vc <= (others => '0'); else vc <= vc + 1; end if;
        else hc <= hc + 1; end if;
        hs_d <= hs_d(2 downto 0) & '1'; vs_d <= vs_d(2 downto 0) & '1'; de_d <= de_d(2 downto 0) & '0';
        if hc >= 656 and hc < 752 then hs_d(0) <= '0'; end if;
        if vc >= 490 and vc < 492 then vs_d(0) <= '0'; end if;
        if hc < 640 and vc < 480 then de_d(0) <= '1'; end if;
        -- Etoile : a l'interieur d'au moins 4 des 5 demi-plans du pentagramme (R = 200)
        x := signed('0' & hc) - 320; y := signed('0' & vc) - 250;
        n := 0;
        for i in 0 to 4 loop
          pa(i) <= resize(x * to_signed(NX(i), 10), 20);
          pb(i) <= resize(y * to_signed(NY(i), 10), 20);
          ps(i) <= pa(i) + pb(i);
          hit(i) <= '0';
          if ps(i) <= 15821 then hit(i) <= '1'; end if;
          if hit(i) = '1' then n := n + 1; end if;
        end loop;
        vga_hs <= hs_d(2); vga_vs <= vs_d(2);
        vga_r <= x"0"; vga_g <= x"0"; vga_b <= x"0";
        if de_d(2) = '1' then
          if n >= 4 then vga_r <= x"F"; vga_g <= x"D"; else vga_b <= x"4"; end if;
        end if;
      end if;
    end if;
  end process;

  ---------------------------------------------------------------- Flash : 0x9F, SCK = 100 MHz / 16
  process (clk)
    variable b : natural range 0 to 127;
  begin
    if rising_edge(clk) then
      fcnt <= fcnt + 1;
      b := to_integer(fcnt(10 downto 4));
      sck <= fcnt(3);
      cs_n <= '1'; mosi <= '0';
      if fcnt(26 downto 11) = 1 and b >= 8 and b < 40 then
        cs_n <= '0';
        if b = 8 or b = 11 or b = 12 or b = 13 or b = 14 or b = 15 then mosi <= '1'; end if;
        if fcnt(3 downto 0) = 8 then id_sh <= id_sh(22 downto 0) & dq_i(1); end if;
      end if;
      if fcnt(26 downto 11) = 2 then id <= id_sh; end if;
    end if;
  end process;
  qspi_cs_n <= cs_n;
  -- IOBUF explicites : un 'Z' constant sur un bit d'inout est propage en lecture par Yosys.
  dq_o <= "110" & mosi; dq_t <= "0010";
  g_dq : for i in 0 to 3 generate
    u : IOBUF port map (I => dq_o(i), T => dq_t(i), O => dq_i(i), IO => qspi_dq(i));
  end generate;

  u_startup : STARTUPE2
    generic map (PROG_USR => "FALSE", SIM_CCLK_FREQ => 0.0)
    port map (CFGCLK => open, CFGMCLK => open, EOS => open, PREQ => open,
              CLK => '0', GSR => '0', GTS => '0', KEYCLEARB => '1', PACK => '0',
              USRCCLKO => sck, USRCCLKTS => '0', USRDONEO => '1', USRDONETS => '1');

  ---------------------------------------------------------------- UART
  process (clk)
    variable c : std_logic_vector(7 downto 0);
  begin
    if rising_edge(clk) then
      rx_s <= rx_s(1 downto 0) & uart_rx;
      if rx_busy = '0' then
        rx_cnt <= BAUD_DIV + BAUD_DIV / 2; rx_bit <= 0;
        if rx_s(2) = '0' then rx_busy <= '1'; end if;
      elsif rx_cnt /= 0 then rx_cnt <= rx_cnt - 1;
      else
        rx_cnt <= BAUD_DIV - 1;
        if rx_bit = 8 then rx_busy <= '0'; rx_byte <= rx_sh;
        else rx_sh <= rx_s(2) & rx_sh(7 downto 1); rx_bit <= rx_bit + 1; end if;
      end if;

      if fcnt = 8192 then msg_i <= 1; end if;
      if tx_bit /= 0 then
        if tx_cnt = 0 then
          tx_cnt <= BAUD_DIV - 1; tx_sh <= '1' & tx_sh(9 downto 1); tx_bit <= tx_bit - 1;
        else tx_cnt <= tx_cnt - 1; end if;
      elsif msg_i /= 0 then
        c := std_logic_vector(to_unsigned(character'pos(MSG(msg_i)), 8));
        case msg_i is
          when 16 => c := hex(id(23 downto 20));
          when 17 => c := hex(id(19 downto 16));
          when 18 => c := hex(id(15 downto 12));
          when 19 => c := hex(id(11 downto 8));
          when 20 => c := hex(id(7 downto 4));
          when 21 => c := hex(id(3 downto 0));
          when 26 => c := hex(rx_byte(7 downto 4));
          when 27 => c := hex(rx_byte(3 downto 0));
          when others => null;
        end case;
        tx_sh <= '1' & c & '0'; tx_bit <= 10; tx_cnt <= BAUD_DIV - 1;
        if msg_i = MSG'length then msg_i <= 0; else msg_i <= msg_i + 1; end if;
      end if;
    end if;
  end process;
  uart_tx <= tx_sh(0);
  led <= std_logic_vector(fcnt(26 downto 19)) & rx_byte;
end architecture;
